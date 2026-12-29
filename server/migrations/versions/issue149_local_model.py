"""Keep each account's choice of local model."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue149"
down_revision: str | None = "issue147"


def upgrade() -> None:
    op.add_column(
        "ai_setting",
        sa.Column("local_model", sa.String(), server_default="", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("ai_setting", "local_model")
