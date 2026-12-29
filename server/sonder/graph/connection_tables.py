"""The table behind the "Me" page: pairs of notes AI was asked about, and your choices.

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
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class ConnectionRow(Base):
    __tablename__ = "connection"
    __table_args__ = (
        # The database refuses another account's note.
        ForeignKeyConstraint(
            ["owner_id", "first_note_id"],
            ["object.owner_id", "object.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["owner_id", "second_note_id"],
            ["object.owner_id", "object.id"],
            ondelete="CASCADE",
        ),
        # One row for a pair, whichever note was saved.
        CheckConstraint("first_note_id < second_note_id", name="ordered_pair"),
        UniqueConstraint("owner_id", "first_note_id", "second_note_id"),
        # "none" is AI's "no", kept so that it is not asked again.
        CheckConstraint(
            "state IN ('suggested', 'kept', 'rejected', 'none')", name="known_state"
        ),
        CheckConstraint(
            "num_nonnulls(reason, first_quote, second_quote) IN (0, 3)",
            name="whole_reason",
        ),
        CheckConstraint(
            "state NOT IN ('suggested', 'kept') OR reason IS NOT NULL",
            name="shown_has_reason",
        ),
        Index(None, "owner_id", "second_note_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    first_note_id: Mapped[UUID]
    second_note_id: Mapped[UUID]
    state: Mapped[str]
    reason: Mapped[str | None]
    first_passage_id: Mapped[UUID]
    first_quote: Mapped[str | None]
    second_passage_id: Mapped[UUID]
    second_quote: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
