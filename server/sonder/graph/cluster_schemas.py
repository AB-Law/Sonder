"""The data of the graph of everything. See clusters.md."""

from enum import StrEnum
from typing import Literal
from uuid import UUID

from sonder.graph.drawn_links import NearLink
from sonder.graph.schemas import Frozen
from sonder.notes.card_service import NoteCard

# A linked group's ID is its top note's, a separate space's is the space's.
GroupId = UUID | Literal["unlinked"]


class ClusterKind(StrEnum):
    LINKED = "linked"
    UNLINKED = "unlinked"
    SEPARATE = "separate"


class Cluster(Frozen):
    id: GroupId
    kind: ClusterKind
    # The top note's name, or the space's. Null for notes with no links.
    name: str | None
    # How many notes the filters leave in it.
    count: int


class ClusterLink(Frozen):
    """The links between two groups, counted once, whichever way they point."""

    from_group_id: GroupId
    to_group_id: GroupId
    count: int
    # None of the counted links is one you made.
    ai_only: bool


class Clusters(Frozen):
    # The largest first.
    groups: tuple[Cluster, ...]
    # Between the groups above.
    links: tuple[ClusterLink, ...]
    # How many groups there are, and how many notes are in all of them.
    total: int
    notes_total: int
    # Send it as `after` for the next groups. Null when there are no more.
    next: int | None


class ClusterNote(NoteCard):
    id: UUID


class OutwardLinks(Frozen):
    """A note's links into another group, counted."""

    note_id: UUID
    group_id: GroupId
    count: int
    # None of the counted links is one you made.
    ai_only: bool


class OpenCluster(Frozen):
    group: Cluster
    # Best first.
    notes: tuple[ClusterNote, ...]
    # The accepted links between those notes.
    links: tuple[NearLink, ...]
    # From those notes to other groups.
    outward: tuple[OutwardLinks, ...]
    # Send it as `after` for the next notes. Null when there are no more.
    next: int | None


class ClusterMatch(Frozen):
    """A note found by name, and the pages it is on."""

    note_id: UUID
    group_id: GroupId
    # Send it as `after` for the page of groups that has its group.
    group_after: int
    # Send it as `after` when opening the group, for the page that draws it.
    after: int
