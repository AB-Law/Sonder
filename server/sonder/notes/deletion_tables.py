"""The table that says which notes were deleted for good."""

from uuid import UUID

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class DeletedNoteRow(Base):
    """Only the ID of a deleted note, so that a late save cannot bring it back."""

    __tablename__ = "deleted_note"

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    note_id: Mapped[UUID] = mapped_column(primary_key=True)
