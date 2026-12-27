"""Add the theme and time zone to the account."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue45"
down_revision: str | None = "0006"


def upgrade() -> None:
    op.add_column(
        "account",
        sa.Column("theme", sa.String(), server_default="system", nullable=False),
    )
    op.add_column("account", sa.Column("time_zone", sa.String(), nullable=True))
    op.create_check_constraint(
        "ck_account_known_theme", "account", "theme IN ('system', 'light', 'dark')"
    )


def downgrade() -> None:
    op.drop_constraint("ck_account_known_theme", "account")
    op.drop_column("account", "time_zone")
    op.drop_column("account", "theme")
