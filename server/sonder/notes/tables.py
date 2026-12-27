"""The tables that hold your writing.

An object is a thing you write, such as a note. Its versions are every saved
text of it. Its passages are its paragraphs, each with an ID that never changes.
"""

from datetime import datetime
from uuid import UUID

from pydantic import JsonValue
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
from sqlalchemy import text as sql
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base
from sonder.notes.type_tables import NoteTypeRow

# Real life. A space that is kept separate will get a world ID of its own.
MAIN_WORLD_ID = UUID(int=0)

# The words of a paragraph, ready to search. "simple" keeps whole words in any
# language. A longer paragraph than this would not fit and would stop the save.
SEARCHED_CHARACTERS = 100_000
_SEARCH_WORDS = (
    "to_tsvector('simple'::regconfig, "
    f"left(normalize(text, NFC), {SEARCHED_CHARACTERS}))"
)


class ObjectRow(Base):
    """One thing you write. Its text lives in its versions."""

    __tablename__ = "object"
    __table_args__ = (
        Index(None, "owner_id"),
        # Lets other tables point at a note of the same owner only.
        UniqueConstraint("owner_id", "id"),
        ForeignKeyConstraint(
            ["owner_id", "type_id"], [NoteTypeRow.owner_id, NoteTypeRow.id]
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    # Whose it is. Its versions and passages belong to the same account.
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    world_id: Mapped[UUID] = mapped_column(server_default=sql(f"'{MAIN_WORLD_ID}'"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # Empty for a plain note.
    type_id: Mapped[UUID | None]


class ObjectVersionRow(Base):
    """One saved text of an object. A row is added for each save, never changed."""

    __tablename__ = "object_version"
    __table_args__ = (
        # Lets other rows point at a version of the same object only.
        UniqueConstraint("object_id", "id"),
        UniqueConstraint("object_id", "number"),
        ForeignKeyConstraint(
            ["object_id", "based_on_id"],
            ["object_version.object_id", "object_version.id"],
        ),
        CheckConstraint("number >= 1", name="number_starts_at_one"),
    )

    # The device chooses this ID, so a change sent twice cannot be stored twice.
    id: Mapped[UUID] = mapped_column(primary_key=True)
    object_id: Mapped[UUID] = mapped_column(ForeignKey("object.id"))
    # The order in which the server stored the versions of one object.
    number: Mapped[int]
    # The version this text was edited from. Empty for the first one. Two rows
    # with the same value are two edits that conflict.
    based_on_id: Mapped[UUID | None]
    # The editor's document, with its formatting.
    content: Mapped[dict[str, JsonValue]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class PassageRow(Base):
    """One paragraph, as it reads now. Older wording stays in the versions."""

    __tablename__ = "passage"
    __table_args__ = (
        ForeignKeyConstraint(
            ["object_id", "changed_in_id"],
            ["object_version.object_id", "object_version.id"],
        ),
        CheckConstraint("position >= 0", name="position_not_negative"),
        Index(None, "object_id", "position"),
        Index(None, "search_words", postgresql_using="gin"),
    )

    # The ID is unique within its object, so text copied into another note
    # does not clash with the paragraph it came from.
    object_id: Mapped[UUID] = mapped_column(ForeignKey("object.id"), primary_key=True)
    id: Mapped[UUID] = mapped_column(primary_key=True)
    # Where it is in the text. Empty once the paragraph is removed; the row is
    # kept so that anything pointing at it still has something to point at.
    position: Mapped[int | None]
    text: Mapped[str]
    changed_in_id: Mapped[UUID]
    # The database keeps this in step with the text. Only queries use it.
    search_words: Mapped[str] = mapped_column(
        TSVECTOR, Computed(_SEARCH_WORDS, persisted=True), deferred=True
    )
