"""The order of a timeline. No date is ever made up for an event without one."""

from collections import defaultdict
from collections.abc import Sequence
from uuid import UUID

from sonder.spaces.timeline_schemas import Side, StoredEvent

_Placed = dict[tuple[UUID, Side], list[StoredEvent]]


def in_order(events: Sequence[StoredEvent]) -> list[StoredEvent]:
    """Earliest first. Give them oldest first: that settles every tie.

    Dated events go by date, ties as they were added. An event with none sits
    right before or after the one it names, and moves with it. Of those on the
    same side, the newest sits closest to it. Events in a circle are left out.
    """
    placed: _Placed = defaultdict(list)
    for event in events:
        if event.placement is not None:
            key = (event.placement.anchor_id, event.placement.side)
            placed[key].append(event)
    dated = sorted(
        (event for event in events if event.date is not None),
        key=lambda event: event.date or "",
    )
    return _unfold(dated, placed)


def _unfold(dated: list[StoredEvent], placed: _Placed) -> list[StoredEvent]:
    """Without recursion, so a long chain of events cannot overflow."""
    ordered: list[StoredEvent] = []
    # The next to handle is last. True means those before it are already out.
    waiting = [(event, False) for event in reversed(dated)]
    while waiting:
        event, ready = waiting.pop()
        if ready:
            ordered.append(event)
            continue
        after = placed.get((event.id, Side.AFTER), [])
        before = placed.get((event.id, Side.BEFORE), [])
        # Oldest first here, so the newest comes out right after its anchor.
        waiting.extend((other, False) for other in after)
        waiting.append((event, True))
        waiting.extend((other, False) for other in reversed(before))
    return ordered


def makes_circle(
    events: Sequence[StoredEvent], event_id: UUID, anchor_id: UUID
) -> bool:
    """Whether placing this event by that one would go round in a circle."""
    anchors = {
        event.id: event.placement.anchor_id
        for event in events
        if event.placement is not None
    }
    seen: set[UUID] = set()
    current: UUID | None = anchor_id
    while current is not None and current not in seen:
        if current == event_id:
            return True
        seen.add(current)
        current = anchors.get(current)
    return False
