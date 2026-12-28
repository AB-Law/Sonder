"""Remember where the boxes on a note's map are."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue68"
down_revision: str | None = "issue51"


def upgrade() -> None:
    op.create_table(
        "map_position",
        sa.Column("map_note_id", sa.Uuid(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("x", sa.Float(), nullable=False),
        sa.Column("y", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("map_note_id", "note_id", name="pk_map_position"),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_map_position_owner_id"
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "map_note_id"],
            ["object.owner_id", "object.id"],
            name="fk_map_position_owner_id_map_note_id",
            ondelete="CASCADE",
        ),
    )


def downgrade() -> None:
    raise NotImplementedError("Dropping this table would lose how you laid out maps.")
