"""When a note was last edited: the time its newest version was stored."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import InstrumentedAttribute
from sqlalchemy.sql.selectable import LateralFromClause

from sonder.notes.tables import ObjectVersionRow


def last_edit(note_id: InstrumentedAttribute[UUID]) -> LateralFromClause:
    """One row with `edited_at`, to join to each note of the outer query."""
    return (
        select(ObjectVersionRow.created_at.label("edited_at"))
        .where(ObjectVersionRow.object_id == note_id)
        .order_by(ObjectVersionRow.number.desc())
        .limit(1)
        .lateral("last_edit")
    )
