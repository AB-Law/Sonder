"""Add the list of notes that are still in the Inbox."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue59"
down_revision: str | None = "issue68"


def upgrade() -> None:
    op.create_table(
        "inbox_note",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_inbox_note_owner_id_account"
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            name="fk_inbox_note_owner_id_object",
        ),
        sa.PrimaryKeyConstraint("owner_id", "note_id", name="pk_inbox_note"),
    )


def downgrade() -> None:
    op.drop_table("inbox_note")
