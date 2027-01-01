"""The table of schedule entries."""

from datetime import date, datetime, time
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class ScheduleEntryRow(Base):
    """One thing planned for one day: at a time, or all day."""

    __tablename__ = "schedule_entry"
    __table_args__ = (
        CheckConstraint(
            "(starts IS NULL AND ends IS NULL) OR "
            "(starts IS NOT NULL AND ends IS NOT NULL AND ends > starts)",
            name="whole_times",
        ),
        Index(None, "owner_id", "day"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    # The day and times as the writer's clock shows them, so that changing time
    # zone never moves an entry.
    day: Mapped[date]
    starts: Mapped[time | None]
    ends: Mapped[time | None]
    title: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
