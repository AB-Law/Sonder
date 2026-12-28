"""Record each call to an AI model."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue144"
down_revision: str | None = "issue171"


def upgrade() -> None:
    op.create_table(
        "ai_call",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("task", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("place", sa.String(), nullable=False),
        sa.Column("result", sa.String(), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False),
        sa.Column("output_tokens", sa.Integer(), nullable=False),
        sa.Column("cost_microdollars", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_ai_call"),
        sa.CheckConstraint(
            "place IN ('local', 'cloud')", name="ck_ai_call_known_place"
        ),
        sa.CheckConstraint(
            "result IN ('answered', 'invalid_answer', 'failed')",
            name="ck_ai_call_known_result",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_ai_call_owner_id"
        ),
    )
    op.create_index(
        "ix_ai_call_owner_id_created_at", "ai_call", ["owner_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_table("ai_call")
