"""Add links between notes."""

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"


def _create_link() -> None:
    op.create_table(
        "link",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("from_id", sa.Uuid(), nullable=False),
        sa.Column("to_id", sa.Uuid(), nullable=False),
        sa.Column("passage_id", sa.Uuid(), nullable=True),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("origin", sa.String(), nullable=False),
        sa.Column("review_state", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_link"),
        sa.ForeignKeyConstraint(["owner_id"], ["account.id"], name="fk_link_owner_id"),
        sa.ForeignKeyConstraint(
            ["owner_id", "from_id"],
            ["object.owner_id", "object.id"],
            name="fk_link_owner_id_from_id",
        ),
        sa.ForeignKeyConstraint(
            ["from_id", "passage_id"],
            ["passage.object_id", "passage.id"],
            name="fk_link_from_id_passage_id",
        ),
        sa.CheckConstraint(
            "kind IN ('relates_to', 'causes', 'part_of', 'contradicts')",
            name="ck_link_known_kind",
        ),
        sa.CheckConstraint("origin IN ('you', 'ai')", name="ck_link_known_origin"),
        sa.CheckConstraint(
            "review_state IN ('suggested', 'accepted', 'rejected')",
            name="ck_link_known_review_state",
        ),
    )


def upgrade() -> None:
    op.create_unique_constraint("uq_object_owner_id_id", "object", ["owner_id", "id"])
    _create_link()
    op.create_index("ix_link_owner_id_from_id", "link", ["owner_id", "from_id"])
    op.create_index("ix_link_owner_id_to_id", "link", ["owner_id", "to_id"])


def downgrade() -> None:
    raise NotImplementedError("Dropping this table would delete your links.")
