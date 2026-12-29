"""Fills a space's overview blocks with the notes that are in it now."""

from collections.abc import Mapping, Sequence
from uuid import UUID

from sonder.notes.service import NoteSummary, NoteType
from sonder.spaces.schemas import Block, BlockNote, OverviewBlock
from sonder.spaces.status_schemas import NoteStatus


def fill_blocks(
    blocks: Sequence[Block],
    types: Sequence[NoteType],
    members: Sequence[UUID],
    notes: Mapping[UUID, NoteSummary],
    statuses: Mapping[UUID, NoteStatus],
) -> list[OverviewBlock]:
    """Each block lists the members of its type, in the order of `members`.

    A member with no summary was deleted since the list was read. `statuses`
    is empty while the space's labels are off.
    """
    names = {note_type.id: note_type.name for note_type in types}
    found = [(note_id, notes[note_id]) for note_id in members if note_id in notes]
    return [
        OverviewBlock(
            note_type_id=block.note_type_id,
            type_name=names[block.note_type_id],
            notes=tuple(
                BlockNote(
                    id=note_id,
                    name=note.name,
                    preview=note.preview,
                    status=statuses.get(note_id),
                )
                for note_id, note in found
                if note.type_id == block.note_type_id
            ),
        )
        for block in blocks
    ]
