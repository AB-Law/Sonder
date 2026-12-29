"""Keep why AI thinks two notes are related, with words from each."""

import sqlalchemy as sa
from alembic import op

revision: str = "issue161"
down_revision: str | tuple[str, ...] | None = ("issue152", "issue163")

_COLUMNS = ("reason", "quote", "to_quote")


def upgrade() -> None:
    for name in _COLUMNS:
        op.add_column("link", sa.Column(name, sa.String(), nullable=True))
    op.add_column("link", sa.Column("to_passage_id", sa.Uuid(), nullable=True))
    op.create_check_constraint(
        "whole_reason",
        "link",
        "num_nonnulls(reason, quote, to_quote, to_passage_id) = 0 OR "
        "(num_nonnulls(reason, quote, to_quote, to_passage_id, passage_id) = 5 "
        "AND origin = 'ai')",
    )


def downgrade() -> None:
    op.drop_constraint("whole_reason", "link")
    op.drop_column("link", "to_passage_id")
    for name in reversed(_COLUMNS):
        op.drop_column("link", name)
