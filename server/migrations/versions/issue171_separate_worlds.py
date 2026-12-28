"""Add separate worlds: a space can keep its notes apart from everything else."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue171"
down_revision: str | None = "issue143"

_MAIN_WORLD = "'00000000-0000-0000-0000-000000000000'::uuid"

_KINDS = "'relates_to', 'causes', 'part_of', 'contradicts', 'based_on'"

# Looks at everything about one note as it is when the transaction ends. It locks
# the rows first and compares afterwards, so a change made at the same moment in
# another transaction is waited for, then seen.
_CHECK_NOTE = """
CREATE FUNCTION check_note_world(note uuid) RETURNS void LANGUAGE plpgsql AS $$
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
            AND a.world_id <> b.world_id
    ) THEN
        RAISE EXCEPTION 'A link joins notes of different worlds.'
            USING ERRCODE = 'check_violation', CONSTRAINT = 'ck_link_one_world';
    END IF;
END $$
"""


def _trigger_function(name: str, body: str) -> None:
    op.execute(
        f"CREATE FUNCTION {name}() RETURNS trigger LANGUAGE plpgsql AS $$\n"
        f"BEGIN\n{body}\nRETURN NULL;\nEND $$"
    )


def _trigger(table: str, when: str, function: str) -> None:
    """Deferred, so a transaction can move notes and spaces in any order."""
    op.execute(
        f"CREATE CONSTRAINT TRIGGER {function} AFTER {when} ON {table} "
        "DEFERRABLE INITIALLY DEFERRED "
        f"FOR EACH ROW EXECUTE FUNCTION {function}()"
    )


def _add_world_checks() -> None:
    op.execute(_CHECK_NOTE)
    _trigger_function("link_world_check", "PERFORM check_note_world(NEW.from_id);")
    _trigger("link", "INSERT OR UPDATE", "link_world_check")
    _trigger_function("object_world_check", "PERFORM check_note_world(NEW.id);")
    _trigger("object", "INSERT OR UPDATE OF world_id", "object_world_check")
    _trigger_function("member_world_check", "PERFORM check_note_world(NEW.object_id);")
    _trigger("space_member", "INSERT OR UPDATE", "member_world_check")
    _trigger_function(
        "space_world_check",
        "PERFORM check_note_world(object_id) "
        "FROM space_member WHERE space_id = NEW.id;",
    )
    _trigger("space", "UPDATE OF kept_separate", "space_world_check")
    _trigger_function(
        "space_left_world_check",
        "IF EXISTS (SELECT 1 FROM object WHERE world_id = OLD.id) THEN\n"
        "RAISE EXCEPTION 'Notes are still in the world of this space.'\n"
        "USING ERRCODE = 'check_violation', CONSTRAINT = 'ck_object_world_has_space';\n"
        "END IF;",
    )
    _trigger("space", "DELETE", "space_left_world_check")


def upgrade() -> None:
    op.add_column(
        "space",
        sa.Column(
            "kept_separate", sa.Boolean(), server_default=sa.false(), nullable=False
        ),
    )
    op.create_check_constraint(
        "ck_space_world_is_not_main",
        "space",
        f"NOT kept_separate OR id <> {_MAIN_WORLD}",
    )
    # Story keeps separate by default. A story that has notes stays as it is,
    # as they may be shared: the person turns it on once they are split.
    op.execute(
        "UPDATE space SET kept_separate = true WHERE template = 'story' "
        "AND NOT EXISTS (SELECT 1 FROM space_member WHERE space_id = space.id)"
    )
    op.drop_constraint("ck_link_known_kind", "link")
    op.create_check_constraint("ck_link_known_kind", "link", f"kind IN ({_KINDS})")
    _add_world_checks()


def downgrade() -> None:
    raise NotImplementedError("Undoing this would mix your separate worlds together.")
