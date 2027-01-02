"""Decides what note one file becomes: its dates, day and who may read it."""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, tzinfo
from pathlib import PurePosixPath
from uuid import UUID, uuid5

from sonder.library.editor_nodes import (
    EditorNode,
    heading,
    lines,
    paragraph,
    text,
)
from sonder.library.folder_labels import Labels, labels_of
from sonder.library.folder_refs import References
from sonder.library.markdown_reading import ReadNote, read_markdown
from sonder.library.markdown_words import Wiki
from sonder.notes.incoming_service import IncomingNote
from sonder.notes.service import PrivacySetting

_DAY = re.compile(r"(\d{4})([-_])(\d{2})\2(\d{2})")
# Writing in these is journal or Inbox text, which the cloud box does not open.
_PRIVATE_FOLDERS = frozenset({"journal", "journals", "daily", "daily notes", "inbox"})
# A zip with no real date for a file says this one.
_NO_DATE = (1980, 1, 1, 0, 0, 0)
_EARLIEST_YEAR = 1900


@dataclass(frozen=True)
class Choices:
    """What holds for every file of one import."""

    cloud_allowed: bool
    # The writer's time zone: a zip keeps the time of day without one.
    zone: tzinfo
    now: datetime
    run_id: UUID


@dataclass(frozen=True)
class FileNote:
    incoming: IncomingNote
    read: ReadNote
    labels: Labels


def file_note(
    path: str,
    markdown: str,
    zipped_at: tuple[int, ...],
    choices: Choices,
    refs: References | None = None,
) -> FileNote:
    """With no `refs`, links between files and pictures stay as words."""
    found = PurePosixPath(path)
    read = (
        read_markdown(markdown)
        if refs is None
        else read_markdown(
            markdown, refs.picture, refs.note, Wiki(refs.wiki_note, refs.wiki_picture)
        )
    )
    labels, left = labels_of(read.fields, read.tags)
    day = _day(found.stem)
    zipped = _zipped_time(zipped_at, choices)
    edited = _sensible(read.fields.edited, choices) or zipped
    created = _sensible(read.fields.created, choices) or zipped
    private = any(part.casefold() in _PRIVATE_FOLDERS for part in found.parts[:-1])
    local = private or not choices.cloud_allowed
    content = _with_title(read, found.stem if day is None else None)
    incoming = IncomingNote(
        # The same every time this run reads the file, so links can name it.
        note_id=read.fields.id or uuid5(choices.run_id, path),
        content=_with_lines(content, left),
        created_at=min(created, edited),
        edited_at=edited,
        day=day,
        setting=PrivacySetting.LOCAL_ONLY if local else PrivacySetting.DEFAULT,
    )
    return FileNote(incoming, read, labels)


def _with_lines(content: EditorNode, left: list[str]) -> EditorNode:
    blocks = content.get("content")
    if not left or not isinstance(blocks, list):
        return content
    return {**content, "content": [*blocks, paragraph(lines("\n".join(left)))]}


def _day(stem: str) -> date | None:
    found = _DAY.fullmatch(stem)
    if found is None:
        return None
    try:
        return date(int(found[1]), int(found[3]), int(found[4]))
    except ValueError:
        return None


def _zipped_time(zipped_at: tuple[int, ...], choices: Choices) -> datetime:
    if tuple(zipped_at) == _NO_DATE:
        return choices.now
    try:
        year, month, day, hour, minute, second = zipped_at
        found = datetime(year, month, day, hour, minute, second, tzinfo=choices.zone)
    except ValueError:
        return choices.now
    return min(found, choices.now)


def _sensible(found: datetime | None, choices: Choices) -> datetime | None:
    """A date from the file, unless it cannot be when the note was written."""
    if found is None or not _EARLIEST_YEAR <= found.year <= choices.now.year + 1:
        return None
    aware = found if found.tzinfo else found.replace(tzinfo=choices.zone)
    return min(aware.astimezone(UTC), choices.now)


def _with_title(read: ReadNote, title: str | None) -> EditorNode:
    """A note's name is its first line, and other apps keep it in the file name.

    So the file name is added as a heading, unless the file starts with one or
    was written by a Sonder export.
    """
    blocks = read.content.get("content")
    if title is None or read.fields.id is not None or not isinstance(blocks, list):
        return read.content
    first = blocks[0] if blocks else None
    if isinstance(first, dict) and first.get("type") == "heading":
        return read.content
    empty = len(blocks) == 1 and isinstance(first, dict) and "content" not in first
    kept = [] if empty else blocks
    return {**read.content, "content": [heading(1, [text(title)]), *kept]}
