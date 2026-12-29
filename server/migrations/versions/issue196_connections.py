"""keep the connections of the "Me" page"""

import sqlalchemy as sa
from alembic import op

revision: str = "issue196"
down_revision: str | tuple[str, ...] | None = "issue166"


def upgrade() -> None:
    op.create_table(
        "connection",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("owner_id", sa.Integer(), nullable=False),
        sa.Column("first_note_id", sa.Uuid(), nullable=False),
        sa.Column("second_note_id", sa.Uuid(), nullable=False),
        sa.Column("state", sa.String(), nullable=False),
        sa.Column("reason", sa.String(), nullable=True),
        sa.Column("first_passage_id", sa.Uuid(), nullable=False),
        sa.Column("first_quote", sa.String(), nullable=True),
        sa.Column("second_passage_id", sa.Uuid(), nullable=False),
        sa.Column("second_quote", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_connection")),
        _of_a_note("first_note_id"),
        _of_a_note("second_note_id"),
        sa.UniqueConstraint(
            "owner_id",
            "first_note_id",
            "second_note_id",
            name=op.f("uq_connection_owner_id_first_note_id_second_note_id"),
        ),
        sa.CheckConstraint(
            "first_note_id < second_note_id",
            name=op.f("ck_connection_ordered_pair"),
        ),
        sa.CheckConstraint(
            "state IN ('suggested', 'kept', 'rejected', 'none')",
            name=op.f("ck_connection_known_state"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(reason, first_quote, second_quote) IN (0, 3)",
            name=op.f("ck_connection_whole_reason"),
        ),
        sa.CheckConstraint(
            "state NOT IN ('suggested', 'kept') OR reason IS NOT NULL",
            name=op.f("ck_connection_shown_has_reason"),
        ),
    )
    op.create_index(
        op.f("ix_connection_owner_id_second_note_id"),
        "connection",
        ["owner_id", "second_note_id"],
    )


def _of_a_note(column: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["owner_id", column],
        ["object.owner_id", "object.id"],
        name=op.f(f"fk_connection_owner_id_{column}"),
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_table("connection")
