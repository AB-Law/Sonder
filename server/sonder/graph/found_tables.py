"""The tables of what AI found in notes, and of your choices about it."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base
from sonder.graph.result_sets import InResultSet, in_a_set


class EntityRow(InResultSet, Base):
    """A person, place or idea. It exists while some note mentions it."""

    __tablename__ = "entity"
    __table_args__ = (
        CheckConstraint("kind IN ('person', 'place', 'idea')", name="known_kind"),
        UniqueConstraint("owner_id", "id"),
        ForeignKeyConstraint(
            ["owner_id", "merged_into"], ["entity.owner_id", "entity.id"]
        ),
        in_a_set(),
        Index(None, "set_id"),
        Index(None, "merged_into"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    kind: Mapped[str]
    name: Mapped[str]
    world_id: Mapped[UUID]
    # The one it was parted from, when its notes went to different worlds.
    split_from: Mapped[UUID | None]
    # The item it is now part of, if you or an answer merged it.
    merged_into: Mapped[UUID | None]
    merged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class MentionRow(InResultSet, Base):
    """Where a found item appears: the note, the paragraph and the words."""

    __tablename__ = "mention"
    __table_args__ = (
        # The database refuses another account's item or note.
        ForeignKeyConstraint(
            ["owner_id", "entity_id"], ["entity.owner_id", "entity.id"]
        ),
        ForeignKeyConstraint(["owner_id", "note_id"], ["object.owner_id", "object.id"]),
        ForeignKeyConstraint(
            ["note_id", "passage_id"], ["passage.object_id", "passage.id"]
        ),
        in_a_set(),
        Index(None, "set_id"),
        Index(None, "owner_id", "note_id"),
        Index(None, "entity_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    entity_id: Mapped[UUID]
    note_id: Mapped[UUID]
    passage_id: Mapped[UUID]
    quote: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class DecisionRow(Base):
    """One "no" of yours. It names notes and words, not rows that a rebuild remakes."""

    __tablename__ = "decision"
    __table_args__ = (
        ForeignKeyConstraint(["owner_id", "note_id"], ["object.owner_id", "object.id"]),
        # Either a rejected link to another note, or a rejected found item.
        CheckConstraint(
            "(other_note_id IS NOT NULL AND kind IS NULL AND name IS NULL) OR "
            "(other_note_id IS NULL AND kind IS NOT NULL AND name IS NOT NULL)",
            name="one_subject",
        ),
        CheckConstraint("kind IN ('person', 'place', 'idea')", name="known_kind"),
        Index(None, "owner_id", "note_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    note_id: Mapped[UUID]
    other_note_id: Mapped[UUID | None]
    kind: Mapped[str | None]
    name: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
