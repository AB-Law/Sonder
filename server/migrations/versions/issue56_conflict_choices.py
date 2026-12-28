"""Remember which of two conflicting versions have been chosen about."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue56"
down_revision: str | None = "issue74"


def upgrade() -> None:
    op.create_table(
        "conflict_choice",
        sa.Column("object_id", sa.Uuid(), nullable=False),
        sa.Column("version_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("object_id", "version_id", name="pk_conflict_choice"),
        sa.ForeignKeyConstraint(
            ["object_id"], ["object.id"], name="fk_conflict_choice_object_id"
        ),
        sa.ForeignKeyConstraint(
            ["object_id", "version_id"],
            ["object_version.object_id", "object_version.id"],
            name="fk_conflict_choice_object_id_object_version",
        ),
    )


def downgrade() -> None:
    op.drop_table("conflict_choice")
