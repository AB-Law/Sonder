"""Add what AI finds in notes, and your choices about it."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue157"
down_revision: str | None = "issue144"

_KINDS = "kind IN ('person', 'place', 'idea')"

# A found item is in the world of the notes it appears in. When a note moves,
# its items move too. One that other notes still mention in the old world is
# parted in two, so that nothing is shared between worlds.
_FOLLOW_WORLD = """
CREATE FUNCTION entity_follow_world() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    moved_to uuid;
    item entity%ROWTYPE;
    copy_id uuid;
BEGIN
    SELECT world_id INTO moved_to FROM object WHERE id = NEW.id;
    FOR item IN
        SELECT * FROM entity WHERE world_id <> moved_to AND id IN (
            SELECT entity_id FROM mention WHERE note_id = NEW.id
        ) FOR UPDATE
    LOOP
        IF NOT EXISTS (
            SELECT 1 FROM mention m JOIN object o ON o.id = m.note_id
            WHERE m.entity_id = item.id AND o.world_id = item.world_id
        ) THEN
            UPDATE entity SET world_id = moved_to WHERE id = item.id;
            CONTINUE;
        END IF;
        SELECT id INTO copy_id FROM entity
            WHERE split_from = item.id AND world_id = moved_to LIMIT 1;
        IF copy_id IS NULL THEN
            copy_id := gen_random_uuid();
            INSERT INTO entity
                (id, owner_id, kind, name, world_id, split_from, created_at)
            VALUES (copy_id, item.owner_id, item.kind, item.name, moved_to,
                item.id, item.created_at);
        END IF;
        UPDATE mention SET entity_id = copy_id
            WHERE entity_id = item.id AND note_id = NEW.id;
    END LOOP;
    RETURN NULL;
END $$
"""

# Refuses a mention whose item is in another world than its note.
_CHECK_WORLD = """
CREATE FUNCTION mention_world_check() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM object WHERE id = NEW.note_id FOR SHARE;
    IF EXISTS (
        SELECT 1 FROM mention m
        JOIN entity e ON e.id = m.entity_id
        JOIN object o ON o.id = m.note_id
        WHERE m.id = NEW.id AND e.world_id <> o.world_id
    ) THEN
        RAISE EXCEPTION 'A found item and its note are in different worlds.'
            USING ERRCODE = 'check_violation', CONSTRAINT = 'ck_mention_one_world';
    END IF;
    RETURN NULL;
END $$
"""


def _id(name: str, *, nullable: bool = False) -> sa.Column[object]:
    return sa.Column(name, sa.Uuid(), nullable=nullable)


def _owner() -> sa.Column[object]:
    return sa.Column("owner_id", sa.Integer(), nullable=False)


def _created_at() -> sa.Column[object]:
    return sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        nullable=False,
    )


def _note_of_owner(table: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["owner_id", "note_id"],
        ["object.owner_id", "object.id"],
        name=f"fk_{table}_owner_id_note_id",
    )


def _create_entity() -> None:
    op.create_table(
        "entity",
        _id("id"),
        _owner(),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        _id("world_id"),
        _id("split_from", nullable=True),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_entity"),
        sa.UniqueConstraint("owner_id", "id", name="uq_entity_owner_id_id"),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_entity_owner_id"
        ),
        sa.CheckConstraint(_KINDS, name="ck_entity_known_kind"),
    )


def _create_mention() -> None:
    op.create_table(
        "mention",
        _id("id"),
        _owner(),
        _id("entity_id"),
        _id("note_id"),
        _id("passage_id"),
        sa.Column("quote", sa.String(), nullable=False),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_mention"),
        sa.ForeignKeyConstraint(
            ["owner_id", "entity_id"],
            ["entity.owner_id", "entity.id"],
            name="fk_mention_owner_id_entity_id",
        ),
        _note_of_owner("mention"),
        sa.ForeignKeyConstraint(
            ["note_id", "passage_id"],
            ["passage.object_id", "passage.id"],
            name="fk_mention_note_id_passage_id",
        ),
    )
    op.create_index("ix_mention_owner_id_note_id", "mention", ["owner_id", "note_id"])
    op.create_index("ix_mention_entity_id", "mention", ["entity_id"])


def _create_decision() -> None:
    op.create_table(
        "decision",
        _id("id"),
        _owner(),
        _id("note_id"),
        _id("other_note_id", nullable=True),
        sa.Column("kind", sa.String(), nullable=True),
        sa.Column("name", sa.String(), nullable=True),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_decision"),
        _note_of_owner("decision"),
        sa.CheckConstraint(
            "(other_note_id IS NOT NULL AND kind IS NULL AND name IS NULL) OR "
            "(other_note_id IS NULL AND kind IS NOT NULL AND name IS NOT NULL)",
            name="ck_decision_one_subject",
        ),
        sa.CheckConstraint(_KINDS, name="ck_decision_known_kind"),
    )
    op.create_index("ix_decision_owner_id_note_id", "decision", ["owner_id", "note_id"])


def upgrade() -> None:
    _create_entity()
    _create_mention()
    _create_decision()
    op.execute(_FOLLOW_WORLD)
    op.execute(_CHECK_WORLD)
    # Deferred, so a transaction can move several notes before they are judged.
    op.execute(
        "CREATE CONSTRAINT TRIGGER entity_follow_world AFTER UPDATE OF world_id "
        "ON object DEFERRABLE INITIALLY DEFERRED "
        "FOR EACH ROW EXECUTE FUNCTION entity_follow_world()"
    )
    op.execute(
        "CREATE CONSTRAINT TRIGGER mention_world_check AFTER INSERT OR UPDATE "
        "ON mention DEFERRABLE INITIALLY DEFERRED "
        "FOR EACH ROW EXECUTE FUNCTION mention_world_check()"
    )


def downgrade() -> None:
    raise NotImplementedError("Dropping these tables would forget what you rejected.")
