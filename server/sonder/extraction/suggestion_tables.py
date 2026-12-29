"""The `dismissed_space_suggestion` table: suggestions the owner said no to."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKeyConstraint, Index, Integer, func
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class DismissedSuggestionRow(Base):
    """One space not to suggest for one note. It goes with either of them."""

    __tablename__ = "dismissed_space_suggestion"
    __table_args__ = (
        # Both sides must belong to the same owner.
        ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["owner_id", "space_id"],
            ["space.owner_id", "space.id"],
            ondelete="CASCADE",
        ),
        Index(None, "owner_id", "space_id"),
    )

    note_id: Mapped[UUID] = mapped_column(primary_key=True)
    space_id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    dismissed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
