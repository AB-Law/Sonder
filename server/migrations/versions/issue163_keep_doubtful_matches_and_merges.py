"""Add merging found items, and keeping the matches AI was not sure of."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue163"
down_revision: tuple[str, ...] = ("issue149", "issue177")

# A merged item points at the one it is now part of. Nothing else is moved, so
# clearing the pointer splits them exactly as they were.
_CHECK_MERGE = """
CREATE FUNCTION entity_merge_check() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    item entity%ROWTYPE;
BEGIN
    SELECT * INTO item FROM entity WHERE id = NEW.id;
    IF item.merged_into IS NULL THEN
        RETURN NULL;
    END IF;
    PERFORM 1 FROM entity WHERE id = item.merged_into FOR SHARE;
    IF EXISTS (
        SELECT 1 FROM entity parent WHERE parent.id = item.merged_into
            AND (parent.world_id <> item.world_id OR parent.kind <> item.kind)
    ) THEN
        RAISE EXCEPTION 'Only two of one kind in one world can be merged.'
            USING ERRCODE = 'check_violation',
                CONSTRAINT = 'ck_entity_merge_one_world';
    END IF;
    IF EXISTS (
        WITH RECURSIVE above(id) AS (
            SELECT item.merged_into
            UNION
            SELECT e.merged_into FROM entity e JOIN above a ON e.id = a.id
                WHERE e.merged_into IS NOT NULL
        )
        SELECT 1 FROM above WHERE id = item.id
    ) THEN
        RAISE EXCEPTION 'An item cannot be merged into itself.'
            USING ERRCODE = 'check_violation', CONSTRAINT = 'ck_entity_merge_no_loop';
    END IF;
    RETURN NULL;
END $$
"""

# When notes move to another world their items follow (see issue157). A merge
# never crosses worlds, so one whose two sides part is undone. An item with no
# mention of its own follows the ones merged into it.
_MERGE_FOLLOWS_WORLD = """
CREATE FUNCTION entity_merge_follow_world() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    item entity%ROWTYPE;
    parent entity%ROWTYPE;
BEGIN
    SELECT * INTO item FROM entity WHERE id = NEW.id;
    IF NOT FOUND THEN
        RETURN NULL;
    END IF;
    SELECT * INTO parent FROM entity WHERE id = item.merged_into;
    IF FOUND AND parent.world_id <> item.world_id THEN
        IF parent.merged_into IS NULL
            AND NOT EXISTS (SELECT 1 FROM mention WHERE entity_id = parent.id)
            AND NOT EXISTS (
                SELECT 1 FROM entity
                WHERE merged_into = parent.id AND world_id <> item.world_id
            )
        THEN
            UPDATE entity SET world_id = item.world_id WHERE id = parent.id;
        ELSE
            UPDATE entity SET merged_into = NULL, merged_at = NULL
                WHERE id = item.id;
        END IF;
    END IF;
    UPDATE entity SET merged_into = NULL, merged_at = NULL
        WHERE merged_into = item.id AND world_id <> item.world_id;
    RETURN NULL;
END $$
"""


def _uuid(name: str, *, nullable: bool = False) -> sa.Column[object]:
    return sa.Column(name, sa.Uuid(), nullable=nullable)


def _time(name: str, *, nullable: bool = False) -> sa.Column[object]:
    default = None if nullable else sa.func.now()
    return sa.Column(
        name, sa.DateTime(timezone=True), server_default=default, nullable=nullable
    )


def _of_owner(column: str, table: str) -> sa.ForeignKeyConstraint:
    """The database refuses another account's note or item."""
    return sa.ForeignKeyConstraint(
        ["owner_id", column],
        [f"{table}.owner_id", f"{table}.id"],
        name=f"fk_suggestion_owner_id_{column}",
        ondelete="CASCADE" if table == "entity" else None,
    )


def _add_merging() -> None:
    op.add_column("entity", _uuid("merged_into", nullable=True))
    op.add_column("entity", _time("merged_at", nullable=True))
    op.create_foreign_key(
        "fk_entity_owner_id_merged_into",
        "entity",
        "entity",
        ["owner_id", "merged_into"],
        ["owner_id", "id"],
    )
    op.create_index("ix_entity_merged_into", "entity", ["merged_into"])


def _create_suggestion() -> None:
    op.create_table(
        "suggestion",
        _uuid("id"),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        _uuid("note_id"),
        _uuid("passage_id"),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("quote", sa.String(), nullable=False),
        _uuid("target_note_id", nullable=True),
        _uuid("target_entity_id", nullable=True),
        sa.Column("state", sa.String(), nullable=False),
        _uuid("merged_entity_id", nullable=True),
        _time("created_at"),
        _time("decided_at", nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_suggestion"),
        _of_owner("note_id", "object"),
        _of_owner("target_note_id", "object"),
        _of_owner("target_entity_id", "entity"),
        _of_owner("merged_entity_id", "entity"),
        sa.CheckConstraint(
            "(target_note_id IS NULL) <> (target_entity_id IS NULL)",
            name="ck_suggestion_one_target",
        ),
        sa.CheckConstraint(
            "state IN ('open', 'approved', 'rejected')",
            name="ck_suggestion_known_state",
        ),
        sa.CheckConstraint(
            "kind IN ('person', 'place', 'idea')", name="ck_suggestion_known_kind"
        ),
    )
    op.create_index(
        "ix_suggestion_owner_id_note_id", "suggestion", ["owner_id", "note_id"]
    )


def upgrade() -> None:
    _add_merging()
    _create_suggestion()
    op.execute(_CHECK_MERGE)
    op.execute(_MERGE_FOLLOWS_WORLD)
    # Deferred, so that items moving to another world together are judged after.
    op.execute(
        "CREATE CONSTRAINT TRIGGER entity_merge_check AFTER INSERT OR UPDATE OF "
        "merged_into ON entity DEFERRABLE INITIALLY DEFERRED "
        "FOR EACH ROW EXECUTE FUNCTION entity_merge_check()"
    )
    op.execute(
        "CREATE CONSTRAINT TRIGGER entity_merge_follow_world AFTER UPDATE OF world_id "
        "ON entity DEFERRABLE INITIALLY DEFERRED "
        "FOR EACH ROW EXECUTE FUNCTION entity_merge_follow_world()"
    )


def downgrade() -> None:
    raise NotImplementedError("Undoing this would forget your merges and answers.")
