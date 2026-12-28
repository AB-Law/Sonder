"""Add spaces and the notes in them."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "issue170"
down_revision: str | None = "issue56"


def _created_at(name: str) -> sa.Column[object]:
    return sa.Column(
        name,
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        nullable=False,
    )


def _create_space() -> None:
    op.create_table(
        "space",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("template", sa.String(), nullable=False),
        sa.Column("has_status", sa.Boolean(), nullable=False),
        sa.Column("has_timeline", sa.Boolean(), nullable=False),
        sa.Column("blocks", postgresql.JSONB(), nullable=False),
        _created_at("created_at"),
        sa.PrimaryKeyConstraint("id", name="pk_space"),
        sa.CheckConstraint(
            "template IN ('story', 'research', 'blank')",
            name="ck_space_known_template",
        ),
        sa.UniqueConstraint("owner_id", "id", name="uq_space_owner_id_id"),
        sa.ForeignKeyConstraint(["owner_id"], ["account.id"], name="fk_space_owner_id"),
    )


def _create_space_member() -> None:
    op.create_table(
        "space_member",
        sa.Column("space_id", sa.Uuid(), nullable=False),
        sa.Column("object_id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        _created_at("added_at"),
        sa.PrimaryKeyConstraint("space_id", "object_id", name="pk_space_member"),
        sa.ForeignKeyConstraint(
            ["owner_id", "space_id"],
            ["space.owner_id", "space.id"],
            name="fk_space_member_owner_id_space_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "object_id"],
            ["object.owner_id", "object.id"],
            name="fk_space_member_owner_id_object_id",
        ),
    )
    op.create_index("ix_space_member_object_id", "space_member", ["object_id"])


def upgrade() -> None:
    _create_space()
    _create_space_member()


def downgrade() -> None:
    raise NotImplementedError("Dropping these tables would delete your spaces.")
