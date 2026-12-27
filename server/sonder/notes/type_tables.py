"""The tables for note types, their fields and the values notes hold."""

from uuid import UUID

from pydantic import JsonValue
from sqlalchemy import ForeignKey, Integer, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from sonder.accounts.service import AccountId
from sonder.database.service import Base


class NoteTypeRow(Base):
    """A kind of note, such as a book, with the fields its notes can fill in."""

    __tablename__ = "note_type"
    __table_args__ = (
        UniqueConstraint("owner_id", "name"),
        # Lets a note point at a type of its own owner only.
        UniqueConstraint("owner_id", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    owner_id: Mapped[AccountId] = mapped_column(Integer, ForeignKey("account.id"))
    name: Mapped[str]


class FieldRow(Base):
    """One field of a type. It belongs to the owner of the type."""

    __tablename__ = "field_definition"
    __table_args__ = (UniqueConstraint("type_id", "name"),)

    id: Mapped[UUID] = mapped_column(primary_key=True)
    type_id: Mapped[UUID] = mapped_column(ForeignKey("note_type.id"))
    position: Mapped[int]
    name: Mapped[str]
    kind: Mapped[str]
    # Only a choice field has any.
    choices: Mapped[list[str]] = mapped_column(JSONB)


class FieldValueRow(Base):
    """What one note holds in one field. It belongs to the owner of the note."""

    __tablename__ = "field_value"

    object_id: Mapped[UUID] = mapped_column(ForeignKey("object.id"), primary_key=True)
    field_id: Mapped[UUID] = mapped_column(
        ForeignKey("field_definition.id"), primary_key=True
    )
    value: Mapped[JsonValue] = mapped_column(JSONB, nullable=False)
