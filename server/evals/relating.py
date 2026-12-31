"""Scores related notes (CONN-1): are the notes that belong together connected?

The sample notes, already saved and each given a type for its kind, are compared
as your own would be.
"""

from collections.abc import Mapping
from uuid import UUID

from evals.schemas import NoteKind, SampleSet
from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AiGateway, AiRequest
from sonder.database.service import Database
from sonder.extraction.service import NoteRelater
from sonder.notes.service import Notes, NoteTypes, ensure_note_types
from sonder.search.service import Meanings


async def related_pairs(
    database: Database,
    gateway: AiGateway,
    owner: AccountId,
    samples: SampleSet,
    ids: Mapping[str, UUID],
) -> tuple[tuple[str, str], ...]:
    """The pairs of sample notes the model connects. Raises a GatewayError."""
    await prepare(database, gateway, owner, samples, ids)
    return await compare_notes(database, gateway, owner, ids, tuple(ids))


async def compare_notes(
    database: Database,
    gateway: AiGateway,
    owner: AccountId,
    ids: Mapping[str, UUID],
    asked: tuple[str, ...],
) -> tuple[tuple[str, str], ...]:
    """Compares each `asked` note with any of the others. They must be prepared."""
    notes = Notes(database)
    relater = NoteRelater(database, gateway)
    called = {note_id: sample for sample, note_id in ids.items()}
    connected: set[frozenset[str]] = set()
    pairs: list[tuple[str, str]] = []
    for sample in asked:
        note_id = ids[sample]
        known = frozenset(
            ids[other] for pair in connected if sample in pair for other in pair
        )
        note = await notes.latest(owner, note_id)
        for found in await relater.find(owner, note, known):
            pair = (sample, called[found.to_note_id])
            connected.add(frozenset(pair))
            pairs.append(pair)
    return tuple(pairs)


async def prepare(
    database: Database,
    gateway: AiGateway,
    owner: AccountId,
    samples: SampleSet,
    ids: Mapping[str, UUID],
) -> None:
    """Gives each note its type, and keeps what its paragraphs mean."""
    await _set_types(database, owner, samples, ids)
    notes, meanings = Notes(database), Meanings(database)
    for note_id in ids.values():
        note = await notes.latest(owner, note_id)
        passages = tuple((note_id, p.id) for p in note.paragraphs)
        made = await gateway.embed(
            owner, AiRequest(task="embed_note", passages=passages)
        )
        async with database.transaction() as session:
            await meanings.replace_in(session, owner, note_id, made)


async def _set_types(
    database: Database,
    owner: AccountId,
    samples: SampleSet,
    ids: Mapping[str, UUID],
) -> None:
    """Notes of other kinds are compared first, so each kind is a type."""
    names = {kind: kind.value.title() for kind in NoteKind}
    async with database.transaction() as session:
        types = await ensure_note_types(session, owner, tuple(names.values()))
    for sample in samples.notes:
        await NoteTypes(database).set_type(
            owner, ids[sample.id], types[names[sample.kind]]
        )
