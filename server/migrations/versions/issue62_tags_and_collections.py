"""Add tags, collections and the notes in them."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue62"
down_revision: str | None = "issue71"


def _create_note_group() -> None:
    name_key = sa.Computed("lower(normalize(name, NFC))", persisted=True)
    op.create_table(
        "note_group",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("name_key", sa.String(), name_key, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_note_group"),
        sa.CheckConstraint(
            "kind IN ('tag', 'collection')", name="ck_note_group_known_kind"
        ),
        sa.UniqueConstraint(
            "owner_id", "kind", "name_key", name="uq_note_group_owner_id_kind_name_key"
        ),
        sa.UniqueConstraint("owner_id", "id", name="uq_note_group_owner_id_id"),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_note_group_owner_id"
        ),
    )


def _create_note_group_member() -> None:
    op.create_table(
        "note_group_member",
        sa.Column("group_id", sa.Uuid(), nullable=False),
        sa.Column("object_id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column(
            "added_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("group_id", "object_id", name="pk_note_group_member"),
        sa.ForeignKeyConstraint(
            ["owner_id", "group_id"],
            ["note_group.owner_id", "note_group.id"],
            name="fk_note_group_member_owner_id_group_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "object_id"],
            ["object.owner_id", "object.id"],
            name="fk_note_group_member_owner_id_object_id",
        ),
    )
    op.create_index(
        "ix_note_group_member_object_id", "note_group_member", ["object_id"]
    )


def upgrade() -> None:
    _create_note_group()
    _create_note_group_member()


def downgrade() -> None:
    raise NotImplementedError("Dropping these tables would delete your sorting.")
