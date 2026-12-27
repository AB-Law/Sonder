"""The table of images in notes. The files themselves are kept outside it."""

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


class ImageRow(Base):
    __tablename__ = "image"
    __table_args__ = (
        # The database refuses an image on another account's note.
        ForeignKeyConstraint(["owner_id", "note_id"], ["object.owner_id", "object.id"]),
        CheckConstraint(
            "content_type IN ('image/png', 'image/jpeg', 'image/gif', 'image/webp')",
            name="known_content_type",
        ),
        Index(None, "owner_id", "note_id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    note_id: Mapped[UUID]
    content_type: Mapped[str]
    # Tells a resent upload from a different file under the same ID.
    sha256: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
