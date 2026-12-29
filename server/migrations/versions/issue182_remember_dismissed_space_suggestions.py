"""Remember dismissed space suggestions."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue182"
down_revision: str | tuple[str, ...] | None = ("issue152", "issue163")


def upgrade() -> None:
    op.create_table(
        "dismissed_space_suggestion",
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("space_id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column(
            "dismissed_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint(
            "note_id", "space_id", name="pk_dismissed_space_suggestion"
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            name="fk_dismissed_space_suggestion_owner_id_note_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "space_id"],
            ["space.owner_id", "space.id"],
            name="fk_dismissed_space_suggestion_owner_id_space_id",
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        "ix_dismissed_space_suggestion_owner_id_space_id",
        "dismissed_space_suggestion",
        ["owner_id", "space_id"],
    )


def downgrade() -> None:
    op.drop_table("dismissed_space_suggestion")
