"""Turns a `connection` row into what is listed, and AI's answer into a row."""

from uuid import UUID, uuid4

from sonder.accounts.service import AccountId
from sonder.graph.connection_schemas import (
    ConnectedNote,
    Connection,
    ConnectionState,
    NewConnection,
)
from sonder.graph.connection_tables import ConnectionRow
from sonder.notes.service import ParagraphKey, PrivacyLevel


def keys_of(row: ConnectionRow) -> tuple[ParagraphKey, ParagraphKey]:
    return (
        (row.first_note_id, row.first_passage_id),
        (row.second_note_id, row.second_passage_id),
    )


def other_end(row: ConnectionRow, note_id: UUID) -> UUID:
    return row.second_note_id if row.first_note_id == note_id else row.first_note_id


def view_of(
    row: ConnectionRow, names: dict[UUID, str], level: PrivacyLevel
) -> Connection:
    quotes = (row.first_quote, row.second_quote)
    return Connection(
        connection_id=row.id,
        state=ConnectionState(row.state),
        reason=row.reason or "",
        level=level,
        found_at=row.created_at,
        notes=tuple(
            ConnectedNote(
                note_id=note, name=names[note], passage_id=passage, quote=quote or ""
            )
            for (note, passage), quote in zip(keys_of(row), quotes, strict=True)
        ),
    )


def new_row(owner: AccountId, new: NewConnection) -> ConnectionRow:
    first, second = sorted((new.one, new.other), key=lambda side: side.note_id)
    row = ConnectionRow(
        id=uuid4(),
        owner_id=owner,
        first_note_id=first.note_id,
        second_note_id=second.note_id,
    )
    fill(row, new)
    return row


def fill(row: ConnectionRow, new: NewConnection) -> None:
    first, second = sorted((new.one, new.other), key=lambda side: side.note_id)
    said_yes = bool(new.reason)
    state = ConnectionState.SUGGESTED if said_yes else ConnectionState.NONE
    row.state = state.value
    row.reason = new.reason or None
    row.first_passage_id, row.second_passage_id = first.passage_id, second.passage_id
    row.first_quote = first.quote if said_yes else None
    row.second_quote = second.quote if said_yes else None
