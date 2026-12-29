"""Turns a stored link into the one other modules see."""

from sonder.graph.schemas import Link, LinkKind, Origin, ReviewState
from sonder.graph.tables import LinkRow


def to_link(row: LinkRow) -> Link:
    return Link(
        id=row.id,
        from_note_id=row.from_id,
        to_note_id=row.to_id,
        kind=LinkKind(row.kind),
        passage_id=row.passage_id,
        origin=Origin(row.origin),
        review_state=ReviewState(row.review_state),
        created_at=row.created_at,
    )
