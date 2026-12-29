"""Keeps why AI asks each question, and the paragraphs that was made from."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "issue254"
down_revision: str | tuple[str, ...] | None = ("issue152", "issue163")


def upgrade() -> None:
    op.add_column("suggestion", sa.Column("reason", sa.String(), nullable=True))
    op.add_column(
        "suggestion",
        sa.Column("reason_sources", postgresql.JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("suggestion", "reason_sources")
    op.drop_column("suggestion", "reason")
