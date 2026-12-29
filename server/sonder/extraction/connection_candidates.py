"""Which of a note's leads are asked about, and in what order. No model is asked."""

from collections.abc import Sequence
from datetime import datetime
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.connection_service import Lead
from sonder.notes.service import (
    MAIN_WORLD_ID,
    NoteReferences,
    ParagraphKey,
    PrivacyLevel,
    note_kinds,
)

# The most pairs asked about each time a note is read.
MOST_ASKED = 3


class ConnectionCandidates:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._notes = NoteReferences(database)

    async def of_note(
        self, owner: AccountId, note_id: UUID, leads: Sequence[Lead]
    ) -> tuple[Lead, ...]:
        """Notes of another kind first, then those furthest apart in time.

        Both notes are in real life and neither paragraph is "no AI". The few
        that only your computer may read are asked first, so that a job waits
        for it before any cloud call is paid for.
        """
        levels = await self._notes.paragraph_privacy(
            owner, {key for lead in leads for key in _keys(lead)}
        )
        ids = {note_id, *(lead.there.note_id for lead in leads)}
        worlds = await self._notes.worlds(owner, ids)
        allowed = [
            lead
            for lead in leads
            if all(worlds.get(key[0]) == MAIN_WORLD_ID for key in _keys(lead))
            and all(
                levels.get(key, PrivacyLevel.NO_AI) is not PrivacyLevel.NO_AI
                for key in _keys(lead)
            )
        ]
        kinds = await note_kinds(self._database, owner, ids)
        edited = await self._notes.edit_times(owner, ids)
        own = kinds.get(note_id)

        def rank(lead: Lead) -> tuple[bool, float]:
            other = lead.there.note_id
            return kinds.get(other) == own, -_apart(edited, note_id, other)

        chosen = sorted(allowed, key=rank)[:MOST_ASKED]

        def cloud_allowed(lead: Lead) -> bool:
            return all(
                levels.get(key) is PrivacyLevel.CLOUD_ALLOWED for key in _keys(lead)
            )

        return tuple(sorted(chosen, key=cloud_allowed))


def _apart(edited: dict[UUID, datetime], one: UUID, other: UUID) -> float:
    if one not in edited or other not in edited:
        return 0.0
    return abs((edited[one] - edited[other]).total_seconds())


def _keys(lead: Lead) -> tuple[ParagraphKey, ParagraphKey]:
    return (
        (lead.here.note_id, lead.here.passage_id),
        (lead.there.note_id, lead.there.passage_id),
    )
