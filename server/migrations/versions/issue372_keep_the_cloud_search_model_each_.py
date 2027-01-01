"""Keep the cloud search model each account chose"""

import sqlalchemy as sa
from alembic import op

revision: str = "issue372"
down_revision: str | tuple[str, ...] | None = ("issue363", "issue364", "issue365")


def upgrade() -> None:
    op.add_column(
        "ai_setting",
        sa.Column("search_model", sa.String(), nullable=False, server_default=""),
    )


def downgrade() -> None:
    op.drop_column("ai_setting", "search_model")
