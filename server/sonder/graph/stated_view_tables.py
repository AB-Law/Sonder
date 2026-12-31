"""The table of the views you state about topics. See stated_views.md.

It is in no set of AI results, so reading everything again leaves it alone.
"""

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
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class StatedViewRow(Base):
    __tablename__ = "stated_view"
    __table_args__ = (
        # The database refuses another account's note.
        ForeignKeyConstraint(
            ["owner_id", "note_id"],
            ["object.owner_id", "object.id"],
            ondelete="CASCADE",
        ),
        CheckConstraint("state IN ('found', 'rejected')", name="known_state"),
        CheckConstraint(
            "state = 'rejected' OR quote IS NOT NULL", name="found_has_quote"
        ),
        Index(None, "owner_id", "note_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    note_id: Mapped[UUID]
    passage_id: Mapped[UUID]
    # The topic by name, so that it outlasts the items a rebuild makes again.
    topic_name: Mapped[str]
    # Set when the topic is a note of yours. No foreign key: the view is of the
    # words in `note_id`, and stays if the topic's note goes.
    topic_note_id: Mapped[UUID | None]
    # Your words. Gone from a rejected view once its note is marked "no AI".
    quote: Mapped[str | None]
    state: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
