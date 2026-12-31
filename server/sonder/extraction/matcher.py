"""Matches the names found in a note to what you already have. It stores nothing."""

from dataclasses import dataclass
from uuid import UUID

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AiGateway
from sonder.database.service import Database
from sonder.extraction.candidates import Candidate, Candidates, Place
from sonder.extraction.comparing import (
    MOST_COMPARED,
    Judgement,
    compare,
    paragraphs_read,
)
from sonder.extraction.findings import Findings, FoundItem
from sonder.extraction.match_answers import Verdict
from sonder.extraction.matches import Matches
from sonder.extraction.name_rules import same_name
from sonder.graph.reason_service import Reason, stamp
from sonder.graph.service import (
    NAME_LENGTH,
    FoundInNote,
    FoundKind,
    KnownItem,
    KnownItems,
    LinkKind,
    NewAiLink,
    NewMention,
    NewSuggestion,
    NoteFindings,
    name_key,
)
from sonder.graph.service import Findings as StoredFindings
from sonder.notes.service import NoteNotFoundError, NoteReferences

# When in doubt between items of one name, one is taken only if it has been
# mentioned this many times as often as the others together.
MUCH_MORE = 4


@dataclass(frozen=True)
class _Match:
    """What one found name was surely matched to, and what is left to ask."""

    entity_id: UUID | None = None
    note_id: UUID | None = None
    suggestions: tuple[NewSuggestion, ...] = ()


@dataclass(frozen=True)
class _Note:
    """What matching needs to know of the note being read."""

    place: Place
    name: str
    before: FoundInNote
    known: tuple[KnownItem, ...]
    rejected: frozenset[tuple[str, str]]
    # Notes you removed an AI link to or from.
    unwanted: frozenset[UUID]
    reading: Findings

    def holds(self, item: FoundItem) -> bool:
        """It already has this item, which stays as it is."""
        return any(
            m.kind.value == item.type.value
            and name_key(m.as_name) == name_key(item.name)
            for m in self.before.mentions
        )

    def linked(self) -> frozenset[UUID]:
        return frozenset(x.link.to_note_id for x in self.before.links)

    def kind_of_link(self, name: str) -> LinkKind:
        """What the text said this note is to `name`, if it said so."""
        return next(
            (
                link.kind
                for link in self.reading.links
                if same_name(link.source, self.name) and same_name(link.target, name)
            ),
            LinkKind.RELATES_TO,
        )


class NameMatcher:
    """Never joins two things that exist: it only says which one a new name means."""

    def __init__(self, database: Database, gateway: AiGateway) -> None:
        self._references = NoteReferences(database)
        self._stored = StoredFindings(database)
        self._items = KnownItems(database)
        self._candidates = Candidates(database)
        self._gateway = gateway

    async def match(self, owner: AccountId, findings: Findings) -> Matches:
        """Raises NoteNotFoundError or a GatewayError."""
        note = await self._note(owner, findings)
        matched: dict[tuple[str, str], _Match] = {}
        mentions: list[NewMention] = []
        links: list[NewAiLink] = []
        for item in findings.items:
            key = (item.type.value, name_key(item.name))
            if key in note.rejected or len(item.name) > NAME_LENGTH:
                continue
            if key not in matched:
                matched[key] = await self._match(note, item)
            match = matched[key]
            mentions.append(_mention(item, match.entity_id))
            if match.note_id is not None:
                links.append(_link(note, item, match.note_id))
        # A link whose kind the text gave comes first, as one note gets one link.
        links.sort(key=lambda link: link.kind is LinkKind.RELATES_TO)
        found = NoteFindings(
            note_id=findings.note_id,
            mentions=tuple(mentions),
            links=tuple(links),
            suggestions=tuple(s for m in matched.values() for s in m.suggestions),
        )
        return Matches(found=found)

    async def _note(self, owner: AccountId, findings: Findings) -> _Note:
        note_id = findings.note_id
        worlds = await self._references.worlds(owner, [note_id])
        if note_id not in worlds:
            raise NoteNotFoundError(note_id)
        place = Place(owner, note_id, worlds[note_id])
        names = await self._references.names(owner, [note_id])
        return _Note(
            place=place,
            name=names.get(note_id, ""),
            before=await self._stored.of_note(owner, note_id),
            known=await self._candidates.known_items(place),
            rejected=await self._items.rejected_in(owner, note_id),
            unwanted=await self._items.unwanted_links(owner, note_id),
            reading=findings,
        )

    async def _match(self, note: _Note, item: FoundItem) -> _Match:
        linked = note.linked()
        notes = await self._candidates.notes(note.place, item)
        # A link made before stands, without asking again.
        kept = [c.note_id for c in notes if c.same_name and c.note_id in linked]
        asked = [] if kept else [c for c in notes if c.note_id not in note.unwanted]
        if not note.holds(item):
            asked += await self._candidates.items(note.place, item, note.known)
        if not asked:
            return _Match(note_id=kept[0] if kept else None)
        if len(asked) > MOST_COMPARED:
            # Those that share only part of the name must not crowd out the rest.
            asked = [c for c in asked if c.same_name] or asked
        found = (note.place.note_id, item.paragraph_id)
        # Read before the model is asked, so a reason is stamped with what it saw.
        read = paragraphs_read(found, asked)
        texts = await self._references.paragraph_texts(note.place.owner, read)
        judged = await compare(self._gateway, note.place.owner, found, asked)
        reasons = [stamp(j.reason, read, texts) for j in judged]
        match = _decide(item, list(zip(asked, judged, reasons, strict=True)))
        if kept:
            return _Match(match.entity_id, kept[0], match.suggestions)
        return match


def _decide(
    item: FoundItem, judged: list[tuple[Candidate, Judgement, Reason | None]]
) -> _Match:
    """A note is linked only if the model called it the same. Two are left to you."""
    sure = [c for c, j, _ in judged if j.verdict is Verdict.SAME and c.same_name]
    notes = [c.note_id for c in sure if c.note_id]
    note_id = notes[0] if len(notes) == 1 else None
    entity_id = _item_meant([(c, j) for c, j, _ in judged])
    taken = {note_id, entity_id} - {None}
    suggestions = tuple(
        NewSuggestion(
            kind=FoundKind(item.type.value),
            name=item.name,
            passage_id=item.paragraph_id,
            quote=item.quote,
            target_note_id=c.note_id,
            target_entity_id=c.entity_id,
            reason=reason,
        )
        for c, j, reason in judged
        if j.verdict is not Verdict.DIFFERENT
        and (c.note_id or c.entity_id) not in taken
    )
    return _Match(entity_id, note_id, suggestions)


def _item_meant(judged: list[tuple[Candidate, Judgement]]) -> UUID | None:
    """The item of this name that the model called the same, if it did.

    If not, the one it did not rule out: a name comes back far more often than
    two people share it. Another item for each doubt would only add to them.
    """
    named = [(c, j) for c, j in judged if c.same_name and c.entity_id]
    sure = [c for c, j in named if j.verdict is Verdict.SAME]
    if sure:
        return max(sure, key=lambda c: c.mentions).entity_id
    left = [c for c, j in named if j.verdict is not Verdict.DIFFERENT and j.asked]
    if not left:
        return None
    most = max(left, key=lambda c: c.mentions)
    others = sum(c.mentions for c in left) - most.mentions
    return most.entity_id if most.mentions >= MUCH_MORE * others else None


def _mention(item: FoundItem, entity_id: UUID | None) -> NewMention:
    return NewMention(
        kind=FoundKind(item.type.value),
        name=item.name,
        passage_id=item.paragraph_id,
        quote=item.quote,
        entity_id=entity_id,
    )


def _link(note: _Note, item: FoundItem, to_note_id: UUID) -> NewAiLink:
    return NewAiLink(
        to_note_id=to_note_id,
        kind=note.kind_of_link(item.name),
        passage_id=item.paragraph_id,
        quote=item.quote,
    )
