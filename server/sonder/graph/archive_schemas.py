"""What an export holds of the graph. Its names are part of the export format."""

from datetime import datetime
from uuid import UUID

from sonder.graph.connection_schemas import ArchivedConnection
from sonder.graph.contradiction_schemas import ArchivedContradiction
from sonder.graph.found_schemas import FoundKind
from sonder.graph.reason_service import Reason
from sonder.graph.schemas import Frozen, Link, MapPosition
from sonder.graph.stated_view_schemas import ArchivedView
from sonder.graph.suggestion_schemas import SuggestionState


class ArchivedLink(Link):
    """A link, with why the two notes are related if AI said they are."""

    # Older exports have none of these.
    reason: str | None = None
    quote: str | None = None
    to_quote: str | None = None
    to_passage_id: UUID | None = None


class ArchivedEntity(Frozen):
    id: UUID
    kind: FoundKind
    name: str
    world_id: UUID
    split_from: UUID | None
    created_at: datetime
    # Older exports have neither.
    merged_into: UUID | None = None
    merged_at: datetime | None = None


class ArchivedMention(Frozen):
    id: UUID
    entity_id: UUID
    note_id: UUID
    passage_id: UUID
    quote: str
    created_at: datetime


class ArchivedSuggestion(Frozen):
    """A match AI was not sure of, and your answer if you gave one."""

    id: UUID
    note_id: UUID
    passage_id: UUID
    kind: FoundKind
    name: str
    quote: str
    target_note_id: UUID | None
    target_entity_id: UUID | None
    state: SuggestionState
    merged_entity_id: UUID | None
    created_at: datetime
    decided_at: datetime | None
    # Older exports have none.
    reason: Reason | None = None


class GraphArchive(Frozen):
    """Everything the graph keeps for one owner, but for your choices."""

    # Also the links that are only suggested, or were rejected.
    links: tuple[ArchivedLink, ...]
    map_positions: tuple[MapPosition, ...]
    # What AI found. Older exports have none.
    entities: tuple[ArchivedEntity, ...] = ()
    mentions: tuple[ArchivedMention, ...] = ()
    suggestions: tuple[ArchivedSuggestion, ...] = ()
    # Older exports have none.
    connections: tuple[ArchivedConnection, ...] = ()
    # Older exports have none.
    views: tuple[ArchivedView, ...] = ()
    # Older exports have none.
    contradictions: tuple[ArchivedContradiction, ...] = ()
