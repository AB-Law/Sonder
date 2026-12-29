"""The connections of the "Me" page: list them, and keep or reject one."""

from collections.abc import Collection
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from fastapi import APIRouter, FastAPI, HTTPException, status

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.database.service import Database
from sonder.extraction.connection_state_service import ConnectionStates
from sonder.graph.connection_service import (
    Connection,
    ConnectionChoice,
    ConnectionNotFoundError,
    Connections,
)
from sonder.graph.schemas import Frozen
from sonder.notes.service import (
    NoteReferences,
    NoteTypes,
    note_kinds,
)


class SourceKind(StrEnum):
    JOURNAL = "journal"
    INBOX = "inbox"
    # Any other note, whatever its type.
    NOTE = "note"


class Source(Frozen):
    """What the page says under a quote, besides the note's name."""

    note_id: UUID
    kind: SourceKind
    type_name: str | None
    edited_at: datetime


class MeConnections(Frozen):
    """Newest first, with whether AI is still looking."""

    waiting: bool
    failed: bool
    connections: tuple[Connection, ...]
    sources: tuple[Source, ...]


class Chosen(Frozen):
    state: ConnectionChoice


class _Me:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)
        self._types = NoteTypes(database)
        self._connections = Connections(database)
        self._states = ConnectionStates(database)

    async def listed(self, owner: AccountId) -> MeConnections:
        jobs = await self._states.of(owner)
        listed = await self._connections.listed(owner)
        return MeConnections(
            waiting=jobs.waiting,
            failed=jobs.failed,
            connections=listed,
            sources=await self._sources(
                owner, {note.note_id for one in listed for note in one.notes}
            ),
        )

    async def _sources(
        self, owner: AccountId, note_ids: Collection[UUID]
    ) -> tuple[Source, ...]:
        kinds = await note_kinds(self._database, owner, note_ids)
        edited = await self._notes.edit_times(owner, note_ids)
        # A typed note's kind is the ID of its type.
        types = {str(kind.id): kind.name for kind in await self._types.all(owner)}
        return tuple(
            Source(
                note_id=note_id,
                kind=SourceKind(kind) if kind in SourceKind else SourceKind.NOTE,
                type_name=types.get(kind),
                edited_at=edited[note_id],
            )
            for note_id, kind in kinds.items()
            # A note can be deleted between the two reads.
            if note_id in edited
        )

    async def choose(
        self, owner: AccountId, connection_id: UUID, to: ConnectionChoice
    ) -> None:
        try:
            await self._connections.choose(owner, connection_id, to)
        except ConnectionNotFoundError:
            raise HTTPException(
                status.HTTP_404_NOT_FOUND, "There is no such connection."
            ) from None


def add_routes(app: FastAPI, database: Database) -> None:
    app.include_router(_router(_Me(database)))


def _router(me: _Me) -> APIRouter:
    router = APIRouter(prefix="/connections", tags=["connections"])

    @router.get("")
    async def list_connections(owner: Owner) -> MeConnections:
        return await me.listed(owner)

    @router.put(
        "/{connection_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
    )
    async def choose_connection(
        connection_id: UUID, chosen: Chosen, owner: Owner
    ) -> None:
        await me.choose(owner, connection_id, chosen.state)

    return router
