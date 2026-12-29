"""Add a second set of AI results, to fill beside the current one."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue165"
down_revision: tuple[str, ...] = ("issue161", "issue182", "issue254")

_TABLES = ("link", "entity", "mention", "suggestion")

# The four functions below are those of issue157, issue163 and issue171, which
# now also know about sets.

# A copy of an item parted by a move stays in the item's set.
_FOLLOW_WORLD = """
CREATE OR REPLACE FUNCTION entity_follow_world()
RETURNS trigger LANGUAGE plpgsql AS $$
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
            INSERT INTO entity (id, owner_id, kind, name, world_id, split_from,
                created_at, set_id)
            VALUES (copy_id, item.owner_id, item.kind, item.name, moved_to,
                item.id, item.created_at, item.set_id);
        END IF;
        UPDATE mention SET entity_id = copy_id
            WHERE entity_id = item.id AND note_id = NEW.id;
    END LOOP;
    RETURN NULL;
END $$
"""

_CHECK_WORLD = """
CREATE OR REPLACE FUNCTION mention_world_check()
RETURNS trigger LANGUAGE plpgsql AS $$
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
    IF EXISTS (
        SELECT 1 FROM mention m JOIN entity e ON e.id = m.entity_id
        WHERE m.id = NEW.id AND e.set_id IS DISTINCT FROM m.set_id
    ) THEN
        RAISE EXCEPTION 'A found item and its mention are in different sets.'
            USING ERRCODE = 'check_violation', CONSTRAINT = 'ck_mention_one_set';
    END IF;
    RETURN NULL;
END $$
"""

_CHECK_MERGE = """
CREATE OR REPLACE FUNCTION entity_merge_check()
RETURNS trigger LANGUAGE plpgsql AS $$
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
        SELECT 1 FROM entity parent WHERE parent.id = item.merged_into
            AND parent.set_id IS DISTINCT FROM item.set_id
    ) THEN
        RAISE EXCEPTION 'Only two of one set can be merged.'
            USING ERRCODE = 'check_violation', CONSTRAINT = 'ck_entity_merge_one_set';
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

# A link of a new set is not there yet, so it does not hold a note in its world.
_CHECK_NOTE = """
CREATE OR REPLACE FUNCTION check_note_world(note uuid)
RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM object WHERE id = note OR id IN (
        SELECT to_id FROM link WHERE from_id = note
        UNION SELECT from_id FROM link WHERE to_id = note
    ) FOR SHARE;
    PERFORM 1 FROM space WHERE id IN (
        SELECT space_id FROM space_member WHERE object_id = note
    ) FOR SHARE;
    IF EXISTS (
        SELECT 1 FROM space_member m
        JOIN space s ON s.id = m.space_id
        JOIN object o ON o.id = m.object_id
        WHERE o.id = note AND o.world_id <>
            CASE WHEN s.kept_separate THEN s.id
            ELSE '00000000-0000-0000-0000-000000000000'::uuid END
    ) THEN
        RAISE EXCEPTION 'A note and its space are in different worlds.'
            USING ERRCODE = 'check_violation',
                CONSTRAINT = 'ck_space_member_one_world';
    END IF;
    IF EXISTS (
        SELECT 1 FROM link l
        JOIN object a ON a.id = l.from_id
        JOIN object b ON b.id = l.to_id AND b.owner_id = l.owner_id
        WHERE (l.from_id = note OR l.to_id = note)
            AND l.kind <> 'based_on' AND l.review_state <> 'rejected'
            AND l.set_id IS NULL
            AND a.world_id <> b.world_id
    ) THEN
        RAISE EXCEPTION 'A link joins notes of different worlds.'
            USING ERRCODE = 'check_violation', CONSTRAINT = 'ck_link_one_world';
    END IF;
END $$
"""


def _create_set() -> None:
    op.create_table(
        "ai_set",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ai_set"),
        sa.UniqueConstraint("owner_id", "id", name="uq_ai_set_owner_id_id"),
        sa.UniqueConstraint("owner_id", name="uq_ai_set_owner_id"),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_ai_set_owner_id"
        ),
    )


def upgrade() -> None:
    _create_set()
    # What is there already has no set ID, so it is the current set.
    for table in _TABLES:
        op.add_column(table, sa.Column("set_id", sa.Uuid(), nullable=True))
        op.create_foreign_key(
            f"fk_{table}_owner_id_set_id",
            table,
            "ai_set",
            ["owner_id", "set_id"],
            ["owner_id", "id"],
            ondelete="CASCADE",
        )
        op.create_index(f"ix_{table}_set_id", table, ["set_id"])
    op.create_check_constraint(
        "ck_link_yours_in_no_set", "link", "origin = 'ai' OR set_id IS NULL"
    )
    for function in (_FOLLOW_WORLD, _CHECK_WORLD, _CHECK_MERGE, _CHECK_NOTE):
        op.execute(function)


def downgrade() -> None:
    raise NotImplementedError("Undoing this would mix the two sets together.")
