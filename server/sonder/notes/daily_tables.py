"""The table that says which note is the journal page of a day."""

from datetime import date
from uuid import UUID

from sqlalchemy import ForeignKey, ForeignKeyConstraint, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base
from sonder.notes.tables import ObjectRow


class DailyPageRow(Base):
    """One account's page for one day. A note listed here is journal text."""

    __tablename__ = "daily_page"
    __table_args__ = (
        UniqueConstraint("note_id"),
        ForeignKeyConstraint(
            ["owner_id", "note_id"], [ObjectRow.owner_id, ObjectRow.id]
        ),
    )

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    # A date, not a moment, so it stays put when the writer changes time zone.
    day: Mapped[date] = mapped_column(primary_key=True)
    note_id: Mapped[UUID]
