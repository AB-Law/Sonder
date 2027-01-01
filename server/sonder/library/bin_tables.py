"""The table of the bin, made by migration issue377."""

from datetime import datetime
from uuid import UUID

from pydantic import JsonValue
from sqlalchemy import DateTime, ForeignKey, Index, Integer, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class BinnedNoteRow(Base):
    """A deleted note that can still be put back: all of it, as one document."""

    __tablename__ = "binned_note"
    __table_args__ = (Index(None, "owner_id", "deleted_at"),)

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    note_id: Mapped[UUID] = mapped_column(primary_key=True)
    # What to call it in the list.
    name: Mapped[str]
    deleted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    snapshot: Mapped[JsonValue] = mapped_column(JSONB, nullable=False)
