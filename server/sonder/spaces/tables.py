"""The tables of spaces and the notes in them."""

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
        Index(None, "object_id"),
    )

    space_id: Mapped[UUID] = mapped_column(primary_key=True)
    object_id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
