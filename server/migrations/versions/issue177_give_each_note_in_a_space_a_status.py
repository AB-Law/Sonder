"""Give each note in a space a status: draft, canon or discarded."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue177"
down_revision: str | None = "issue147"


def upgrade() -> None:
    op.add_column(
        "space_member",
        sa.Column("status", sa.String(), server_default="draft", nullable=False),
    )
    op.create_check_constraint(
        "known_status", "space_member", "status IN ('draft', 'canon', 'discarded')"
    )


def downgrade() -> None:
    op.drop_constraint("known_status", "space_member")
    op.drop_column("space_member", "status")
