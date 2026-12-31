"""keep the views you state about topics, and the switch that finds them"""

import sqlalchemy as sa
from alembic import op

revision: str = "issue273"
down_revision: str | tuple[str, ...] | None = "issue290"


def upgrade() -> None:
    op.create_table(
        "stated_view",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("passage_id", sa.Uuid(), nullable=False),
        sa.Column("topic_name", sa.String(), nullable=False),
        sa.Column("topic_note_id", sa.Uuid(), nullable=True),
        sa.Column("quote", sa.String(), nullable=True),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stated_view")),
        sa.ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            name=op.f("fk_stated_view_owner_id_note_id"),
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "state IN ('found', 'rejected')",
            name=op.f("ck_stated_view_known_state"),
        ),
        sa.CheckConstraint(
            "state = 'rejected' OR quote IS NOT NULL",
            name=op.f("ck_stated_view_found_has_quote"),
        ),
    )
    op.create_index(
        op.f("ix_stated_view_owner_id_note_id"),
        "stated_view",
        ["owner_id", "note_id"],
    )
    op.create_table(
        "view_switch",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("on", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("owner_id", name=op.f("pk_view_switch")),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["account.id"],
            name=op.f("fk_view_switch_owner_id_account"),
        ),
    )


def downgrade() -> None:
    op.drop_table("view_switch")
    op.drop_table("stated_view")
