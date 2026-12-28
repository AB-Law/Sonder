"""Remember the IDs of notes deleted for good, so that none comes back."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue74"
down_revision: str | None = "issue59"


def upgrade() -> None:
    op.create_table(
        "deleted_note",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("owner_id", "note_id", name="pk_deleted_note"),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_deleted_note_owner_id"
        ),
    )


def downgrade() -> None:
    raise NotImplementedError("Dropping this table would let deleted notes come back.")
