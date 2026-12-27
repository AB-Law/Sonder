"""Add images in notes."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue51"
down_revision: str | None = "issue57"


def upgrade() -> None:
    op.create_table(
        "image",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("content_type", sa.String(), nullable=False),
        sa.Column("sha256", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_image"),
        sa.ForeignKeyConstraint(["owner_id"], ["account.id"], name="fk_image_owner_id"),
        sa.ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            name="fk_image_owner_id_note_id",
        ),
        sa.CheckConstraint(
            "content_type IN ('image/png', 'image/jpeg', 'image/gif', 'image/webp')",
            name="ck_image_known_content_type",
        ),
    )
    op.create_index("ix_image_owner_id_note_id", "image", ["owner_id", "note_id"])


def downgrade() -> None:
    raise NotImplementedError("Dropping this table would lose track of your images.")
