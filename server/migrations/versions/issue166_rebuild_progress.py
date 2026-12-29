"""keep how far a rebuild of the ai results has got"""

import sqlalchemy as sa
from alembic import op

revision: str = "issue166"
down_revision: str | tuple[str, ...] | None = "issue165"


def upgrade() -> None:
    op.create_table(
        "rebuild",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("set_id", sa.Uuid(), nullable=False),
        sa.Column("choice", sa.String(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("ticket", sa.Integer(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        _made_at(),
        sa.PrimaryKeyConstraint("owner_id", name=op.f("pk_rebuild")),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name=op.f("fk_rebuild_owner_id")
        ),
        _with_the_set("fk_rebuild_owner_id_set_id"),
        sa.CheckConstraint(
            "choice IN ('local', 'cloud')", name=op.f("ck_rebuild_known_choice")
        ),
        sa.CheckConstraint(
            "state IN ('reading', 'paused_limit', 'stopped', 'ready')",
            name=op.f("ck_rebuild_known_state"),
        ),
    )
    op.create_table(
        "rebuild_note",
        sa.Column("set_id", sa.Uuid(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("failed", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("set_id", "note_id", name=op.f("pk_rebuild_note")),
        sa.ForeignKeyConstraint(
            ["note_id"],
            ["object.id"],
            name=op.f("fk_rebuild_note_note_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name=op.f("fk_rebuild_note_owner_id")
        ),
        _with_the_set("fk_rebuild_note_owner_id_set_id"),
    )


def _made_at() -> sa.Column[object]:
    return sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        nullable=False,
    )


def _with_the_set(name: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["owner_id", "set_id"],
        ["ai_set.owner_id", "ai_set.id"],
        name=op.f(name),
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_table("rebuild_note")
    op.drop_table("rebuild")
