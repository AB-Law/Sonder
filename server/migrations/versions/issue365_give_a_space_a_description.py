"""give a space a description"""

import sqlalchemy as sa
from alembic import op

revision: str = "issue365"
down_revision: str | tuple[str, ...] | None = "issue324"


def upgrade() -> None:
    column = sa.Column("description", sa.String(), server_default="", nullable=False)
    op.add_column("space", column)


def downgrade() -> None:
    op.drop_column("space", "description")
