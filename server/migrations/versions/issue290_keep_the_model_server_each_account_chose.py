"""keep the model server each account chose"""

import sqlalchemy as sa
from alembic import op

revision: str = "issue290"
down_revision: str | tuple[str, ...] | None = "issue196"


def upgrade() -> None:
    op.create_table(
        "ai_server",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("address", sa.String(), nullable=False),
        sa.Column("message_type", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("thinking", sa.String(), nullable=False),
        sa.Column("confirmed", sa.Boolean(), nullable=False),
        sa.Column("locked_key", sa.LargeBinary(), nullable=True),
        sa.Column("key_last_four", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("owner_id", name=op.f("pk_ai_server")),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name=op.f("fk_ai_server_owner_id_account")
        ),
        sa.CheckConstraint(
            "message_type IN ('openai', 'anthropic')",
            name=op.f("ck_ai_server_known_message_type"),
        ),
    )


def downgrade() -> None:
    op.drop_table("ai_server")
