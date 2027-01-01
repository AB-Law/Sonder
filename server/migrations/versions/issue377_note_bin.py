"""keep deleted notes in a bin"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "issue377"
down_revision: str | tuple[str, ...] | None = "issue372"


def upgrade() -> None:
    op.create_table(
        "binned_note",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column(
            "deleted_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("snapshot", postgresql.JSONB(), nullable=False),
        sa.PrimaryKeyConstraint("owner_id", "note_id", name=op.f("pk_binned_note")),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["account.id"],
            name=op.f("fk_binned_note_owner_id_account"),
        ),
    )
    op.create_index(
        op.f("ix_binned_note_owner_id_deleted_at"),
        "binned_note",
        ["owner_id", "deleted_at"],
    )


def downgrade() -> None:
    op.drop_table("binned_note")
