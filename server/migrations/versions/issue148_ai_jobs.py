"""Keep track of the AI work each note is waiting for."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue148"
down_revision: str | None = "issue144"


def upgrade() -> None:
    op.create_table(
        "ai_job",
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("task", sa.String(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("ticket", sa.Integer(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("failure", sa.String(), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("note_id", "task", name="pk_ai_job"),
        sa.CheckConstraint(
            "status IN ('waiting', 'done', 'failed', 'cancelled')",
            name="ck_ai_job_known_status",
        ),
        sa.ForeignKeyConstraint(
            ["note_id"],
            ["object.id"],
            name="fk_ai_job_note_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_ai_job_owner_id"
        ),
    )
    op.create_index("ix_ai_job_owner_id_status", "ai_job", ["owner_id", "status"])


def downgrade() -> None:
    op.drop_table("ai_job")
