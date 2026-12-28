"""Which AI work each note is waiting for, or has had."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, func
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class AiJobRow(Base):
    """One task on one note. It goes when the note is deleted."""

    __tablename__ = "ai_job"
    __table_args__ = (
        CheckConstraint(
            "status IN ('waiting', 'done', 'failed', 'cancelled')",
            name="known_status",
        ),
        Index(None, "owner_id", "status"),
    )

    note_id: Mapped[UUID] = mapped_column(
        ForeignKey("object.id", ondelete="CASCADE"), primary_key=True
    )
    task: Mapped[str] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    # The newest version this job was queued for.
    version_id: Mapped[UUID]
    status: Mapped[str]
    ticket: Mapped[int]
    attempts: Mapped[int]
    failure: Mapped[str | None]
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
