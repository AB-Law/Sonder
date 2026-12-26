"""Add the tables for notes, their versions and their paragraphs."""

from datetime import datetime

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"


def _created_at() -> sa.Column[datetime]:
    return sa.Column(
        "created_at",
        sa.DateTime(timezone=True),
        server_default=sa.func.now(),
        nullable=False,
    )


def _create_object() -> None:
    op.create_table(
        "object",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "world_id",
            sa.Uuid(),
            server_default=sa.text("'00000000-0000-0000-0000-000000000000'"),
            nullable=False,
        ),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_object"),
    )


def _create_object_version() -> None:
    op.create_table(
        "object_version",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("object_id", sa.Uuid(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("based_on_id", sa.Uuid(), nullable=True),
        sa.Column("content", postgresql.JSONB(), nullable=False),
        _created_at(),
        sa.PrimaryKeyConstraint("id", name="pk_object_version"),
        sa.UniqueConstraint("object_id", "id", name="uq_object_version_object_id_id"),
        sa.UniqueConstraint(
            "object_id", "number", name="uq_object_version_object_id_number"
        ),
        sa.ForeignKeyConstraint(
            ["object_id"], ["object.id"], name="fk_object_version_object_id"
        ),
        sa.ForeignKeyConstraint(
            ["object_id", "based_on_id"],
            ["object_version.object_id", "object_version.id"],
            name="fk_object_version_object_id_based_on_id",
        ),
        sa.CheckConstraint(
            "number >= 1", name="ck_object_version_number_starts_at_one"
        ),
    )


def _create_passage() -> None:
    op.create_table(
        "passage",
        sa.Column("object_id", sa.Uuid(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=True),
        sa.Column("text", sa.String(), nullable=False),
        sa.Column("changed_in_id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("object_id", "id", name="pk_passage"),
        sa.ForeignKeyConstraint(
            ["object_id"], ["object.id"], name="fk_passage_object_id"
        ),
        sa.ForeignKeyConstraint(
            ["object_id", "changed_in_id"],
            ["object_version.object_id", "object_version.id"],
            name="fk_passage_object_id_changed_in_id",
        ),
        sa.CheckConstraint("position >= 0", name="ck_passage_position_not_negative"),
    )
    op.create_index(
        "ix_passage_object_id_position", "passage", ["object_id", "position"]
    )


def upgrade() -> None:
    _create_object()
    _create_object_version()
    _create_passage()


def downgrade() -> None:
    raise NotImplementedError("Dropping these tables would delete your writing.")
