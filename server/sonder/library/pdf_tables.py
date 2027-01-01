"""The table of files kept with notes, made by migration issue324.

The files themselves are beside the images, in the account's folder.
"""

from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, ForeignKeyConstraint, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class AttachedFileRow(Base):
    __tablename__ = "attached_file"
    __table_args__ = (
        # The database refuses a file on another account's note.
        ForeignKeyConstraint(["owner_id", "note_id"], ["object.owner_id", "object.id"]),
        Index(None, "owner_id", "note_id"),
        Index(None, "owner_id", "sha256"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    note_id: Mapped[UUID]
    name: Mapped[str]
    sha256: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
