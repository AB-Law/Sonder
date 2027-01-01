"""The tables of spaces, the notes in them and their timelines."""

from datetime import datetime
from uuid import UUID

from pydantic import JsonValue
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    UniqueConstraint,
    false,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class SpaceRow(Base):
    __tablename__ = "space"
    __table_args__ = (
        CheckConstraint(
            "template IN ('story', 'research', 'blank')", name="known_template"
        ),
        CheckConstraint(
            "NOT kept_separate OR id <> '00000000-0000-0000-0000-000000000000'",
            name="world_is_not_main",
        ),
        # Lets a membership point at a space of its own owner only.
        UniqueConstraint("owner_id", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    name: Mapped[str]
    template: Mapped[str]
    description: Mapped[str] = mapped_column(server_default="")
    has_status: Mapped[bool]
    has_timeline: Mapped[bool]
    # Whether it has a world of its own, whose ID is the space's.
    kept_separate: Mapped[bool] = mapped_column(server_default=false())
    # The overview blocks, in the order they show.
    blocks: Mapped[list[JsonValue]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class SpaceMemberRow(Base):
    """One note in one space. Removing it leaves both of them."""

    __tablename__ = "space_member"
    __table_args__ = (
        # Both sides must belong to the same owner.
        ForeignKeyConstraint(
            ["owner_id", "space_id"],
            ["space.owner_id", "space.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["owner_id", "object_id"], ["object.owner_id", "object.id"]
        ),
        CheckConstraint(
            "status IN ('draft', 'canon', 'discarded')", name="known_status"
        ),
        Index(None, "object_id"),
    )

    space_id: Mapped[UUID] = mapped_column(primary_key=True)
    object_id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    # Kept while the space's labels are off.
    status: Mapped[str] = mapped_column(server_default="draft")
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class TimelineEventRow(Base):
    """One event of a space's timeline: it has a date, or a place by another."""

    __tablename__ = "timeline_event"
    __table_args__ = (
        ForeignKeyConstraint(
            ["owner_id", "space_id"],
            ["space.owner_id", "space.id"],
            ondelete="CASCADE",
        ),
        # Checked at the end, so events can be written back in any order.
        ForeignKeyConstraint(
            ["space_id", "anchor_id"],
            ["timeline_event.space_id", "timeline_event.id"],
            deferrable=True,
            initially="DEFERRED",
        ),
        # The note must be in the space. Once it leaves, or is deleted, the
        # event stays and no longer names it.
        ForeignKeyConstraint(
            ["space_id", "note_id"],
            ["space_member.space_id", "space_member.object_id"],
            ondelete="SET NULL (note_id)",
        ),
        CheckConstraint(
            "(date IS NULL) <> (anchor_id IS NULL)", name="date_or_placement"
        ),
        CheckConstraint("(side IS NULL) = (anchor_id IS NULL)", name="whole_placement"),
        CheckConstraint("words IS NULL OR anchor_id IS NOT NULL", name="placed_words"),
        CheckConstraint("side IN ('before', 'after')", name="known_side"),
        CheckConstraint("anchor_id <> id", name="not_by_itself"),
        Index(None, "space_id", "anchor_id"),
        Index(None, "space_id", "note_id"),
    )

    # The device chooses the event ID, and it is the space's own.
    space_id: Mapped[UUID] = mapped_column(primary_key=True)
    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    name: Mapped[str]
    date: Mapped[str | None]
    side: Mapped[str | None]
    anchor_id: Mapped[UUID | None]
    words: Mapped[str | None]
    note_id: Mapped[UUID | None]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
