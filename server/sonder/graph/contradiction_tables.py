"""The table of possible contradictions between canon notes. See contradictions.md.

It is in no set of AI results, so reading everything again leaves it alone.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class ContradictionRow(Base):
    """Two paragraphs of two notes that may not both be true."""

    __tablename__ = "contradiction"
    __table_args__ = (
        # The database refuses another account's note, on both sides.
        ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["owner_id", "other_note_id"],
            ["object.owner_id", "object.id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("state IN ('open', 'dismissed')", name="known_state"),
        CheckConstraint(
            "state = 'dismissed' OR (quote IS NOT NULL AND other_quote IS NOT NULL)",
            name="open_has_quotes",
        ),
        CheckConstraint("note_id <> other_note_id", name="two_notes"),
        Index(None, "owner_id", "note_id"),
        Index(None, "owner_id", "other_note_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    note_id: Mapped[UUID]
    passage_id: Mapped[UUID]
    # Your words. Gone from a dismissed one once either note is marked "no AI".
    quote: Mapped[str | None]
    other_note_id: Mapped[UUID]
    other_passage_id: Mapped[UUID]
    other_quote: Mapped[str | None]
    # What AI says clashes. It goes with the quotes.
    reason: Mapped[str]
    state: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
