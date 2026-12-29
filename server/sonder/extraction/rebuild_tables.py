"""How far a rebuild of the AI results has got. Holds no text from any note."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


def _with_the_set() -> ForeignKeyConstraint:
    """A thrown away or accepted set takes its progress with it."""
    return ForeignKeyConstraint(
        ["owner_id", "set_id"], ["ai_set.owner_id", "ai_set.id"], ondelete="CASCADE"
    )


class RebuildRow(Base):
    """One account's rebuild: at most one at a time."""

    __tablename__ = "rebuild"
    __table_args__ = (
        _with_the_set(),
        CheckConstraint("choice IN ('local', 'cloud')", name="known_choice"),
        CheckConstraint(
            "state IN ('reading', 'paused_limit', 'stopped', 'ready')",
            name="known_state",
        ),
    )

    owner_id: Mapped[AccountId] = mapped_column(
        Integer, ForeignKey("account.id"), primary_key=True
    )
    set_id: Mapped[UUID]
    choice: Mapped[str]
    state: Mapped[str]
    # Raised by each queuing, so that an older step does nothing.
    ticket: Mapped[int]
    # Failures in a row on the note being read.
    attempts: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class RebuildNoteRow(Base):
    """A note that has been read into the new set, at this version."""

    __tablename__ = "rebuild_note"
    __table_args__ = (_with_the_set(),)

    set_id: Mapped[UUID] = mapped_column(primary_key=True)
    note_id: Mapped[UUID] = mapped_column(
        ForeignKey("object.id", ondelete="CASCADE"), primary_key=True
    )
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    version_id: Mapped[UUID]
    # Given up on: the model could not read it.
    failed: Mapped[bool]
