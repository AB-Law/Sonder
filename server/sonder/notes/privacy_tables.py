"""The table that says what the writer chose about who may read a note."""

from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, ForeignKeyConstraint, Integer
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base
from sonder.notes.tables import ObjectRow


class NotePrivacyRow(Base):
    """A choice made for one note. A note with no row has the default."""

    __tablename__ = "note_privacy"
    __table_args__ = (
        ForeignKeyConstraint(
            ["owner_id", "note_id"], [ObjectRow.owner_id, ObjectRow.id]
        ),
        CheckConstraint(
            "setting IN ('local_only', 'cloud_allowed', 'no_ai')",
            name="known_setting",
        ),
    )

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    note_id: Mapped[UUID] = mapped_column(primary_key=True)
    setting: Mapped[str]
