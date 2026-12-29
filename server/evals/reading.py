"""Scores a real model: the sample notes are saved, then read like your own."""

from uuid import UUID, uuid4

from pydantic import JsonValue, SecretStr

from evals.relating import related_pairs
from evals.schemas import Answers, FoundItem, Link, Note, NoteAnswer, SampleSet
from sonder.accounts.service import AccountId, Accounts, NewAccount
from sonder.ai_gateway.service import (
    AiGateway,
    Embedder,
    InvalidAnswerError,
    Place,
    Provider,
)
from sonder.database.service import Database
from sonder.extraction.service import Findings, NoteReader
from sonder.notes.service import NewNote, Notes


async def read_samples(
    database: Database,
    provider: Provider,
    samples: SampleSet,
    embedder: Embedder | None = None,
) -> Answers:
    """Related notes are only looked for with an embedder.

    Needs an empty database. Raises ModelUnavailableError if the model is off."""
    owner = await scoring_account(database)
    # The notes are made up and the database is thrown away, so a cloud model
    # being compared can stand where the local one does, with no spending cap.
    gateway = AiGateway(database, {Place.LOCAL: provider}, embedder)
    reader = NoteReader(database, gateway)
    notes = Notes(database)
    answered: list[NoteAnswer] = []
    ids: dict[str, UUID] = {}
    for sample in samples.notes:
        note_id = ids[sample.id] = await save_sample(notes, owner, sample)
        try:
            found = await reader.read(owner, note_id)
        except InvalidAnswerError:
            # Broken twice: the note counts as one where nothing was found.
            answered.append(NoteAnswer(note_id=sample.id))
        else:
            answered.append(_answer(sample.id, found))
    related: tuple[tuple[str, str], ...] = ()
    if embedder is not None:
        related = await related_pairs(database, gateway, owner, samples, ids)
    return Answers(notes=tuple(answered), related=related)


async def scoring_account(database: Database) -> AccountId:
    accounts = Accounts(database)
    await accounts.register(
        NewAccount(
            name="Scoring",
            email="scoring@example.com",
            password=SecretStr(uuid4().hex),
        )
    )
    owner = await accounts.owner_id()
    if owner is None:
        raise RuntimeError("The scoring account was not made.")
    return owner


async def save_sample(notes: Notes, owner: AccountId, sample: Note) -> UUID:
    paragraphs: list[JsonValue] = [
        {
            "type": "paragraph",
            "attrs": {"id": str(uuid4())},
            "content": [{"type": "text", "text": line}],
        }
        for line in sample.text.splitlines()
        if line
    ]
    note = NewNote(
        note_id=uuid4(),
        version_id=uuid4(),
        content={"type": "doc", "content": paragraphs},
    )
    await notes.create(owner, note)
    return note.note_id


def _answer(sample_id: str, found: Findings) -> NoteAnswer:
    # One item quoted twice is one suggestion. Matching items across notes is a
    # later task, so every item has a label of its own.
    items = dict.fromkeys((item.type, item.name) for item in found.items)
    return NoteAnswer(
        note_id=sample_id,
        items=tuple(
            FoundItem(type=kind, name=name, entity=f"{sample_id}-{number}")
            for number, (kind, name) in enumerate(items)
        ),
        links=tuple(
            dict.fromkeys(
                Link(source=link.source, kind=link.kind, target=link.target)
                for link in found.links
            )
        ),
    )
