"""What goes into and comes out of the store of found items, and what can go wrong."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import Field

from sonder.graph.reason_service import Reason
from sonder.graph.schemas import Frozen, Link, LinkError, LinkKind
from sonder.notes.service import PrivacyLevel

NAME_LENGTH = 200


class FoundKind(StrEnum):
    PERSON = "person"
    PLACE = "place"
    IDEA = "idea"


class NewMention(Frozen):
    """A person, place or idea found in one paragraph."""

    kind: FoundKind
    name: str = Field(min_length=1, max_length=NAME_LENGTH, pattern=r"\S")
    passage_id: UUID
    # Words copied from that paragraph.
    quote: str = Field(min_length=1)
    # The item it was matched to. Empty means no match is known.
    entity_id: UUID | None = None


class NewAiLink(Frozen):
    """A link AI found from the note to another of your notes."""

    to_note_id: UUID
    kind: LinkKind = LinkKind.RELATES_TO
    passage_id: UUID
    quote: str = Field(min_length=1)


class NewSuggestion(Frozen):
    """A name in a paragraph that may mean a note or an item you already have."""

    kind: FoundKind
    name: str = Field(min_length=1, max_length=NAME_LENGTH, pattern=r"\S")
    passage_id: UUID
    quote: str = Field(min_length=1)
    target_note_id: UUID | None = None
    target_entity_id: UUID | None = None
    # Why AI asks, where a model said.
    reason: Reason | None = None


class NoteFindings(Frozen):
    """Everything found in one note. It takes the place of what was there."""

    note_id: UUID
    mentions: tuple[NewMention, ...] = ()
    links: tuple[NewAiLink, ...] = ()
    # What AI was not sure of. Unlike the rest, these add up.
    suggestions: tuple[NewSuggestion, ...] = ()


class FoundMention(Frozen):
    """`level` says which models may read it: that of its paragraph."""

    mention_id: UUID
    entity_id: UUID
    kind: FoundKind
    name: str
    # The name this note has it by, where that differs after a merge.
    as_name: str
    passage_id: UUID
    quote: str
    level: PrivacyLevel


class AiLink(Frozen):
    """`level` is the stricter of its paragraph's and the other note's."""

    link: Link
    level: PrivacyLevel


class FoundInNote(Frozen):
    mentions: tuple[FoundMention, ...]
    links: tuple[AiLink, ...]


class Decision(Frozen):
    """A "no" of yours, about a link to `other_note_id` or a found item."""

    id: UUID
    note_id: UUID
    other_note_id: UUID | None = None
    kind: FoundKind | None = None
    name: str | None = None
    created_at: datetime


class FindingsError(LinkError):
    """Nothing was stored."""


class FoundNoteNotFoundError(FindingsError):
    """A note named in the findings does not exist."""


class QuoteNotInNoteError(FindingsError):
    """A quote is not in its paragraph, so the note has changed or it was made up."""


class FoundAcrossWorldsError(FindingsError):
    """A link or a match joins two worlds."""


class UnknownEntityError(FindingsError):
    """The item it was matched to does not exist, or is of another kind."""


class MentionNotFoundError(FindingsError):
    """There is no such found item."""


class NothingRejectedError(FindingsError):
    """There is no "no" of yours to take back."""
