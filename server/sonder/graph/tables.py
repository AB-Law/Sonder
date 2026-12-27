"""The table of links between notes."""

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
            "kind IN ('relates_to', 'causes', 'part_of', 'contradicts')",
            name="known_kind",
        ),
        CheckConstraint("origin IN ('you', 'ai')", name="known_origin"),
        CheckConstraint(
            "review_state IN ('suggested', 'accepted', 'rejected')",
            name="known_review_state",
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
    kind: Mapped[str]
    origin: Mapped[str]
    review_state: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
