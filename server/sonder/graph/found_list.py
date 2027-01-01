"""What the Details panel lists for a note: AI's links and found items."""

from collections.abc import Iterable, Sequence
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph import repository, suggestion_storing
from sonder.graph.findings import Findings
from sonder.graph.found_rules import name_key
from sonder.graph.found_schemas import AiLink, FoundKind, FoundMention
from sonder.graph.questions import Questions
from sonder.graph.schemas import Frozen, LinkKind
from sonder.graph.suggestion_schemas import Question, SuggestionState
from sonder.notes.service import NoteReferences, PrivacyLevel, strictest


class ListedLink(Frozen):
    """An AI link from the note. `quote` is the paragraph it was found in."""

    link_id: UUID
    to_note_id: UUID
    name: str
    kind: LinkKind
    passage_id: UUID | None
    quote: str


class FoundPlace(Frozen):
    mention_id: UUID
    passage_id: UUID
    quote: str
    as_name: str


class ListedItem(Frozen):
    """A person, place or idea, with every place the note mentions it.

    `level` is the strictest of those paragraphs': its name came from them.
    """

    entity_id: UUID
    kind: FoundKind
    name: str
    places: tuple[FoundPlace, ...]
    level: PrivacyLevel


class FoundList(Frozen):
    links: tuple[ListedLink, ...]
    items: tuple[ListedItem, ...]
    # "Is this your note?" An item against an item waits for the review queue.
    questions: tuple[Question, ...] = ()


class FoundLists:
    def __init__(self, database: Database) -> None:
        self._database = database
        self._findings = Findings(database)
        self._questions = Questions(database)
        self._notes = NoteReferences(database)

    async def of_note(self, owner: AccountId, note_id: UUID) -> FoundList:
        """Raises FoundNoteNotFoundError.

        An item with the name of this note, or of one it links to, is left out:
        it has its note already.
        """
        found = await self._findings.of_note(owner, note_id)
        async with self._database.transaction() as session:
            rows = await repository.accepted_from(session, owner, note_id)
        names = await self._notes.names(owner, {row.to_id for row in rows})
        own = await self._notes.names(owner, [note_id])
        linked = {name_key(name) for name in (names | own).values()}
        asked = tuple(
            x for x in await self._questions.open(owner, note_id) if x.target_note_id
        )
        # Its name is in the question, or you already said which note it is.
        linked |= {name_key(x.name) for x in asked}
        async with self._database.transaction() as session:
            linked |= {
                name_key(x.name)
                for x in await suggestion_storing.of_note(session, owner, note_id)
                if x.state == SuggestionState.APPROVED and x.target_note_id in names
            }
        return FoundList(
            links=await self._links(owner, note_id, found.links, names),
            items=_items(x for x in found.mentions if name_key(x.name) not in linked),
            questions=asked,
        )

    async def _links(
        self,
        owner: AccountId,
        note_id: UUID,
        links: Sequence[AiLink],
        names: dict[UUID, str],
    ) -> tuple[ListedLink, ...]:
        passages = {x.link.passage_id for x in links if x.link.passage_id}
        texts = await self._notes.paragraph_texts(
            owner, {(note_id, passage) for passage in passages}
        )
        return tuple(
            ListedLink(
                link_id=x.link.id,
                to_note_id=x.link.to_note_id,
                name=names[x.link.to_note_id],
                kind=x.link.kind,
                passage_id=x.link.passage_id,
                quote=texts.get((note_id, x.link.passage_id), "")
                if x.link.passage_id
                else "",
            )
            for x in links
            if x.link.to_note_id in names
        )


def _items(mentions: Iterable[FoundMention]) -> tuple[ListedItem, ...]:
    """One for each item, in the order it was first found."""
    grouped: dict[UUID, list[FoundMention]] = {}
    for mention in mentions:
        grouped.setdefault(mention.entity_id, []).append(mention)
    return tuple(
        ListedItem(
            entity_id=entity_id,
            kind=found[0].kind,
            name=found[0].name,
            level=strictest(x.level for x in found),
            places=tuple(
                FoundPlace(
                    mention_id=x.mention_id,
                    passage_id=x.passage_id,
                    quote=x.quote,
                    as_name=x.as_name,
                )
                for x in found
            ),
        )
        for entity_id, found in grouped.items()
    )
