"""The tables for tags, collections and the notes in them."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    Computed,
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
from sonder.notes.tables import ObjectRow


class GroupRow(Base):
    """A tag or a collection."""

    __tablename__ = "note_group"
    __table_args__ = (
        CheckConstraint("kind IN ('tag', 'collection')", name="known_kind"),
        # "Work" and "work" are the same name. A tag and a collection may share one.
        UniqueConstraint("owner_id", "kind", "name_key"),
        # Lets a membership point at a group of its own owner only.
        UniqueConstraint("owner_id", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    kind: Mapped[str]
    name: Mapped[str]
    # The database keeps this in step with the name. Only queries use it.
    name_key: Mapped[str] = mapped_column(
        Computed("lower(normalize(name, NFC))", persisted=True), deferred=True
    )


class GroupMemberRow(Base):
    """One note in one group. Removing it leaves both of them."""

    __tablename__ = "note_group_member"
    __table_args__ = (
        # Both sides must belong to the same owner.
        ForeignKeyConstraint(
            ["owner_id", "group_id"],
            [GroupRow.owner_id, GroupRow.id],
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["owner_id", "object_id"], [ObjectRow.owner_id, ObjectRow.id]
        ),
        Index(None, "object_id"),
    )

    group_id: Mapped[UUID] = mapped_column(primary_key=True)
    object_id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
