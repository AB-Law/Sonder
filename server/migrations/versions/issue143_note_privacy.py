"""Keep what was chosen about who may read a note."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue143"
down_revision: str | None = "issue170"


def upgrade() -> None:
    op.create_table(
        "note_privacy",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("setting", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("owner_id", "note_id", name="pk_note_privacy"),
        sa.CheckConstraint(
            "setting IN ('local_only', 'cloud_allowed', 'no_ai')",
            name="ck_note_privacy_known_setting",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_note_privacy_owner_id"
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            name="fk_note_privacy_owner_id_note_id",
        ),
    )


def downgrade() -> None:
    raise NotImplementedError("Dropping this table would open private notes to AI.")
