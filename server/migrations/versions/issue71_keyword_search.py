"""Add the words of each paragraph, indexed for keyword search."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import TSVECTOR

revision: str = "issue71"
down_revision: str | None = "issue45"


def upgrade() -> None:
    # A stored generated column is filled in for existing rows too, so notes
    # written before search can be found.
    words = sa.Computed(
        "to_tsvector('simple'::regconfig, left(normalize(text, NFC), 100000))",
        persisted=True,
    )
    op.add_column("passage", sa.Column("search_words", TSVECTOR, words, nullable=False))
    op.create_index(
        "ix_passage_search_words", "passage", ["search_words"], postgresql_using="gin"
    )


def downgrade() -> None:
    op.drop_index("ix_passage_search_words", table_name="passage")
    op.drop_column("passage", "search_words")
