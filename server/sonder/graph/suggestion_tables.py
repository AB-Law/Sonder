"""The table of matches AI was not sure of, and of your answers to them."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base
from sonder.graph.result_sets import InResultSet, in_a_set


class SuggestionRow(InResultSet, Base):
    """Does this name in this note mean that note, or that item?"""

    __tablename__ = "suggestion"
    __table_args__ = (
        # The database refuses another account's note or item.
        ForeignKeyConstraint(["owner_id", "note_id"], ["object.owner_id", "object.id"]),
        ForeignKeyConstraint(
            ["owner_id", "target_note_id"], ["object.owner_id", "object.id"]
        ),
        ForeignKeyConstraint(
            ["owner_id", "target_entity_id"],
            ["entity.owner_id", "entity.id"],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["owner_id", "merged_entity_id"],
            ["entity.owner_id", "entity.id"],
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "(target_note_id IS NULL) <> (target_entity_id IS NULL)",
            name="one_target",
        ),
        CheckConstraint(
            "state IN ('open', 'approved', 'rejected')", name="known_state"
        ),
        CheckConstraint("kind IN ('person', 'place', 'idea')", name="known_kind"),
        in_a_set(),
        Index(None, "set_id"),
        Index(None, "owner_id", "note_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    note_id: Mapped[UUID]
    passage_id: Mapped[UUID]
    kind: Mapped[str]
    name: Mapped[str]
    quote: Mapped[str]
    target_note_id: Mapped[UUID | None]
    target_entity_id: Mapped[UUID | None]
    state: Mapped[str]
    # Why AI asks, and the paragraphs that sentence was made from.
    reason: Mapped[str | None]
    reason_sources: Mapped[list[dict[str, str]] | None] = mapped_column(
        JSONB(none_as_null=True)
    )
    # What an approval merged into the target, so that it can be taken back.
    merged_entity_id: Mapped[UUID | None]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
