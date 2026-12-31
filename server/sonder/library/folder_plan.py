"""Reads every file once, to know which note each becomes before any is stored.

A link between two files has to name the other note, so this comes first. It
also finds out what kind of value each field holds in all the files.
"""

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from pathlib import PurePosixPath
from uuid import UUID

from sonder.database.service import Database
from sonder.library import folder_import_repository as repository
from sonder.library.folder_note import FileNote, file_note
from sonder.library.folder_refs import Contents
from sonder.library.folder_tally import Run, fingerprint
from sonder.library.folder_zip import (
    MarkdownFile,
    UnreadableFileError,
    markdown_entries,
    read_file,
)
from sonder.library.markdown_fields import FieldValue
from sonder.library.markdown_words import NoteTarget
from sonder.notes.incoming_service import destination, name_of
from sonder.notes.service import NoteError

# The values seen for each field, by the names of its type and itself.
FieldSamples = dict[tuple[str, str], list[FieldValue]]


@dataclass(frozen=True)
class Plan:
    targets: Mapping[str, NoteTarget]
    samples: Mapping[tuple[str, str], list[FieldValue]]


@dataclass
class _Making:
    targets: dict[str, NoteTarget] = field(default_factory=dict[str, NoteTarget])
    samples: FieldSamples = field(
        default_factory=dict[tuple[str, str], list[FieldValue]]
    )
    # The note that each day's journal page is planned to be.
    days: dict[date, UUID] = field(default_factory=dict[date, UUID])


async def plan(database: Database, run: Run, contents: Contents) -> Plan:
    made = _Making()
    for entry in markdown_entries(contents.archive):
        try:
            file = await asyncio.to_thread(read_file, contents.archive, entry)
            found = file_note(file.path, file.text, file.zipped_at, run.choices)
            await _add(database, run, file, found, made)
        except (UnreadableFileError, NoteError, ValueError, RecursionError):
            continue  # The import itself names it.
    return Plan(made.targets, made.samples)


async def _add(
    database: Database, run: Run, file: MarkdownFile, found: FileNote, made: _Making
) -> None:
    name = PurePosixPath(file.path).name
    note = found.incoming
    async with database.transaction() as session:
        known = await repository.by_path(session, run.owner, fingerprint(file.path))
        note_id = (
            known.note_id
            if known is not None
            else await repository.moved_from(
                session, run.owner, fingerprint(name), file.sha256, run.run_id
            )
        )
        if note_id is None:
            planned = made.days.get(note.day) if note.day else None
            note_id = planned or await destination(session, run.owner, note)
        if note.day is not None:
            made.days.setdefault(note.day, note_id)
        shown = await name_of(session, run.owner, note_id, note.content)
    stem = PurePosixPath(file.path).stem
    made.targets[file.path] = NoteTarget(str(note_id), shown or stem, stem)
    if found.labels.type_name is not None:
        for key, value in found.labels.values.items():
            made.samples.setdefault((found.labels.type_name, key), []).append(value)
