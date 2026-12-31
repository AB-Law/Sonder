"""keep possible contradictions between canon notes"""

import sqlalchemy as sa
from alembic import op

revision: str = "issue180"
down_revision: str | tuple[str, ...] | None = "issue273"


def upgrade() -> None:
    op.create_table(
        "contradiction",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("note_id", sa.Uuid(), nullable=False),
        sa.Column("passage_id", sa.Uuid(), nullable=False),
        sa.Column("quote", sa.String(), nullable=True),
        sa.Column("other_note_id", sa.Uuid(), nullable=False),
        sa.Column("other_passage_id", sa.Uuid(), nullable=False),
        sa.Column("other_quote", sa.String(), nullable=True),
        sa.Column("reason", sa.String(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_contradiction")),
        sa.ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            name=op.f("fk_contradiction_owner_id_note_id"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["owner_id", "other_note_id"],
            ["object.owner_id", "object.id"],
            name=op.f("fk_contradiction_owner_id_other_note_id"),
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "state IN ('open', 'dismissed')",
            name=op.f("ck_contradiction_known_state"),
        ),
        sa.CheckConstraint(
            "state = 'dismissed' OR (quote IS NOT NULL AND other_quote IS NOT NULL)",
            name=op.f("ck_contradiction_open_has_quotes"),
        ),
        sa.CheckConstraint(
            "note_id <> other_note_id",
            name=op.f("ck_contradiction_two_notes"),
        ),
    )
    op.create_index(
        op.f("ix_contradiction_owner_id_note_id"),
        "contradiction",
        ["owner_id", "note_id"],
    )
    op.create_index(
        op.f("ix_contradiction_owner_id_other_note_id"),
        "contradiction",
        ["owner_id", "other_note_id"],
    )


def downgrade() -> None:
    op.drop_table("contradiction")
