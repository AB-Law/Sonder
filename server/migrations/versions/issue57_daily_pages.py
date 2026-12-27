"""Add the journal page of each day."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue57"
down_revision: str | None = "issue62"


def upgrade() -> None:
    op.create_table(
        "daily_page",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_daily_page_owner_id_account"
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            name="fk_daily_page_owner_id_object",
        ),
        sa.PrimaryKeyConstraint("owner_id", "day", name="pk_daily_page"),
        sa.UniqueConstraint("note_id", name="uq_daily_page_note_id"),
    )


def downgrade() -> None:
    op.drop_table("daily_page")
