"""Give every note an owner."""

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"


def upgrade() -> None:
    op.add_column("object", sa.Column("owner_id", sa.Integer(), nullable=True))
    # Until now a copy could have only one account, so existing notes are its
    # notes. With notes but no account, the next step fails and nothing changes.
    op.execute("UPDATE object SET owner_id = (SELECT id FROM account)")
    op.alter_column("object", "owner_id", nullable=False)
    op.create_foreign_key(
        "fk_object_owner_id", "object", "account", ["owner_id"], ["id"]
    )
    op.create_index("ix_object_owner_id", "object", ["owner_id"])


def downgrade() -> None:
    raise NotImplementedError("Dropping the owner would mix up whose notes are whose.")
