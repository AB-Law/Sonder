"""Keep the chosen cloud model and the locked API keys."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue146"
down_revision: str | None = "issue144"

_KNOWN_COMPANY = "company IN ('anthropic', 'openai')"


def upgrade() -> None:
    op.create_table(
        "ai_setting",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("company", sa.String(), nullable=False),
        sa.Column("model", sa.String(), nullable=False),
        sa.Column("monthly_cap_microdollars", sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint("owner_id", name="pk_ai_setting"),
        sa.CheckConstraint(_KNOWN_COMPANY, name="ck_ai_setting_known_company"),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_ai_setting_owner_id"
        ),
    )
    op.create_table(
        "ai_key",
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("company", sa.String(), nullable=False),
        sa.Column("locked_key", sa.LargeBinary(), nullable=False),
        sa.Column("last_four", sa.String(), nullable=False),
        sa.Column(
            "saved_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("owner_id", "company", name="pk_ai_key"),
        sa.CheckConstraint(_KNOWN_COMPANY, name="ck_ai_key_known_company"),
        sa.ForeignKeyConstraint(
            ["owner_id"], ["account.id"], name="fk_ai_key_owner_id"
        ),
    )


def downgrade() -> None:
    op.drop_table("ai_key")
    op.drop_table("ai_setting")
