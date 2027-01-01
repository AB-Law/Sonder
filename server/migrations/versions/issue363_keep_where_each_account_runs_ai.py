"""Keep where each account runs AI"""

import sqlalchemy as sa
from alembic import op

revision: str = "issue363"
down_revision: str | tuple[str, ...] | None = "issue324"


def upgrade() -> None:
    op.add_column(
        "ai_setting",
        sa.Column("runs_on", sa.String(), nullable=False, server_default="computer"),
    )
    op.create_check_constraint(
        "known_place", "ai_setting", "runs_on IN ('computer', 'cloud', 'own_server')"
    )


def downgrade() -> None:
    op.drop_constraint("known_place", "ai_setting")
    op.drop_column("ai_setting", "runs_on")
