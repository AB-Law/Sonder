"""The table that says which notes are still in the Inbox."""

from uuid import UUID

from sqlalchemy import ForeignKey, ForeignKeyConstraint, Integer
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base
from sonder.notes.tables import ObjectRow


class InboxNoteRow(Base):
    """A captured thought that is not sorted yet. A note listed here is private."""

    __tablename__ = "inbox_note"
    __table_args__ = (
        ForeignKeyConstraint(
            ["owner_id", "note_id"], [ObjectRow.owner_id, ObjectRow.id]
        ),
    )

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    note_id: Mapped[UUID] = mapped_column(primary_key=True)
