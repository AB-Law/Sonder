"""Add the schedule, and the account's choice to show it."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue364"
down_revision: str | None = "issue324"


def upgrade() -> None:
    op.create_table(
        "schedule_entry",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("starts", sa.Time(), nullable=True),
        sa.Column("ends", sa.Time(), nullable=True),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(starts IS NULL AND ends IS NULL) OR "
            "(starts IS NOT NULL AND ends IS NOT NULL AND ends > starts)",
            name=op.f("ck_schedule_entry_whole_times"),
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_schedule_entry_owner_id_account"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_schedule_entry"),
    )
    op.create_index(
        "ix_schedule_entry_owner_id_day", "schedule_entry", ["owner_id", "day"]
    )
    op.add_column(
        "account",
        sa.Column(
            "schedule_shown",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("account", "schedule_shown")
    op.drop_table("schedule_entry")
