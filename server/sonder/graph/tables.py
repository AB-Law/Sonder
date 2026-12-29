"""The tables of links between notes, and of where their boxes sit on a map."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class LinkRow(Base):
    __tablename__ = "link"
    __table_args__ = (
        # The database refuses a link from another account's note.
        ForeignKeyConstraint(["owner_id", "from_id"], ["object.owner_id", "object.id"]),
        ForeignKeyConstraint(
            ["from_id", "passage_id"], ["passage.object_id", "passage.id"]
        ),
        CheckConstraint(
            "kind IN ('relates_to', 'causes', 'part_of', 'contradicts', 'based_on')",
            name="known_kind",
        ),
        CheckConstraint("origin IN ('you', 'ai')", name="known_origin"),
        CheckConstraint(
            "review_state IN ('suggested', 'accepted', 'rejected')",
            name="known_review_state",
        ),
        # A related note has all four, and only AI says two notes are related.
        CheckConstraint(
            "num_nonnulls(reason, quote, to_quote, to_passage_id) = 0 OR "
            "(num_nonnulls(reason, quote, to_quote, to_passage_id, passage_id) = 5 "
            "AND origin = 'ai')",
            name="whole_reason",
        ),
        Index(None, "owner_id", "from_id"),
        Index(None, "owner_id", "to_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    from_id: Mapped[UUID]
    # No foreign key: the link stays, and shows as removed, after its target goes.
    to_id: Mapped[UUID]
    passage_id: Mapped[UUID | None]
    # Why AI thinks the two notes are related, with words from each. `quote` is
    # from `passage_id`, and `to_quote` from the other note's `to_passage_id`.
    reason: Mapped[str | None]
    quote: Mapped[str | None]
    to_quote: Mapped[str | None]
    to_passage_id: Mapped[UUID | None]
    kind: Mapped[str]
    origin: Mapped[str]
    review_state: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class MapPositionRow(Base):
    """Where one note's box sits on the map of another, or on its own."""

    __tablename__ = "map_position"
    __table_args__ = (
        # The database refuses a place on another account's map.
        ForeignKeyConstraint(
            ["owner_id", "map_note_id"],
            ["object.owner_id", "object.id"],
            ondelete="CASCADE",
        ),
    )

    map_note_id: Mapped[UUID] = mapped_column(primary_key=True)
    # No foreign key, as for a link's target: the box outlives its note.
    note_id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    x: Mapped[float]
    y: Mapped[float]
