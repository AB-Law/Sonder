"""Lays an export out as Markdown files, one for each note. No files are written.

A file starts with its note's fields, and ends with its links to other notes.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import time
from posixpath import relpath
from urllib.parse import quote
from uuid import UUID

from sonder.graph.service import Link, LinkKind, Origin, ReviewState
from sonder.library.export_schemas import Export
from sonder.library.file_names import Names
from sonder.library.markdown import escape, to_markdown
from sonder.notes.service import ArchivedGroup, ArchivedNote
from sonder.schedule.service import ArchivedEntry
from sonder.spaces.service import ArchivedTimelineSpace

LINK_WORDS: Mapping[LinkKind, str] = {
    LinkKind.RELATES_TO: "Relates to",
    LinkKind.CAUSES: "Causes",
    LinkKind.PART_OF: "Part of",
    LinkKind.CONTRADICTS: "Contradicts",
    LinkKind.BASED_ON: "Based on",
}


@dataclass(frozen=True)
class _Page:
    note: ArchivedNote
    name: str
    path: str


def markdown_files(export: Export) -> dict[str, str]:
    """The text of each file, by its path in the folder."""
    pages = _pages(export)
    images = {str(image.id): image.file for image in export.images if image.file}
    files = {page.path: _file(export, page, pages, images) for page in pages.values()}
    if export.schedule:
        files["schedule.md"] = _schedule(export)
    return files


def _schedule(export: Export) -> str:
    """One line for each entry, by day."""

    def line(entry: ArchivedEntry) -> str:
        if entry.starts is None or entry.ends is None:
            when = "all day"
        else:
            when = f"{entry.starts:%H:%M} to {entry.ends:%H:%M}"
        return f"- {entry.day.isoformat()}, {when}: {escape(entry.title)}"

    ordered = sorted(export.schedule, key=lambda e: (e.day, e.starts or time.min))
    return "# Schedule\n\n" + "\n".join(line(entry) for entry in ordered) + "\n"


def _pages(export: Export) -> dict[UUID, _Page]:
    days = {page.note_id: page.day.isoformat() for page in export.notes.daily_pages}
    inbox = frozenset(export.notes.inbox)
    names = Names()
    pages: dict[UUID, _Page] = {}
    for note in export.notes.notes:
        name = days.get(note.id) or _name(note)
        folder = "journal" if note.id in days else "notes"
        folder = "inbox" if note.id in inbox else folder
        pages[note.id] = _Page(note, name, names.path(folder, name))
    return pages


def _name(note: ArchivedNote) -> str:
    """The first paragraph that has words, as the app names a note."""
    lines = (p.text for p in note.passages if p.position is not None)
    return next((" ".join(line.split()) for line in lines if line.strip()), "")


def _file(
    export: Export,
    page: _Page,
    pages: Mapping[UUID, _Page],
    images: Mapping[str, str],
) -> str:
    folder = page.path.split("/")[0]

    def image(image_id: str) -> str | None:
        found = images.get(image_id)
        return quote(relpath(found, folder)) if found else None

    latest = page.note.versions[-1].content if page.note.versions else {"type": "doc"}
    parts = [
        _front_matter(export, page.note),
        to_markdown(latest, image),
        _files(export, page),
        _links(export, page, pages),
    ]
    return "\n\n".join(part for part in parts if part) + "\n"


def _files(export: Export, page: _Page) -> str:
    folder = page.path.split("/")[0]
    lines = [
        f"- [{escape(kept.name)}]({quote(relpath(kept.file, folder))})"
        for kept in export.files
        if kept.note_id == page.note.id and kept.file
    ]
    return "\n".join(["## Files", "", *lines]) if lines else ""


def _front_matter(export: Export, note: ArchivedNote) -> str:
    edited = note.versions[-1].created_at if note.versions else note.created_at
    lines = [
        "---",
        f"id: {note.id}",
        f"created: {note.created_at.isoformat()}",
        f"edited: {edited.isoformat()}",
        *_type_lines(export, note),
        *_group_lines("tags", export.notes.tags, note.id),
        *_group_lines("collections", export.notes.collections, note.id),
        *_group_lines("spaces", export.spaces, note.id),
        "---",
    ]
    return "\n".join(lines)


def _quoted(value: object) -> str:
    """A JSON string or number is also a YAML one."""
    return json.dumps(value, ensure_ascii=False)


def _type_lines(export: Export, note: ArchivedNote) -> list[str]:
    kind = next((t for t in export.notes.types if t.id == note.type_id), None)
    if kind is None:
        return []
    values = {value.field_id: value.value for value in note.field_values}
    fields = [
        f"  {_quoted(field.name)}: {_quoted(values[field.id])}"
        for field in kind.fields
        if field.id in values
    ]
    return [f"type: {_quoted(kind.name)}", *(["fields:", *fields] if fields else [])]


def _group_lines(
    key: str,
    groups: tuple[ArchivedGroup, ...] | tuple[ArchivedTimelineSpace, ...],
    note_id: UUID,
) -> list[str]:
    names = [
        group.name
        for group in groups
        if any(member.note_id == note_id for member in group.members)
    ]
    return [f"{key}: [{', '.join(map(_quoted, names))}]"] if names else []


def _links(export: Export, page: _Page, pages: Mapping[UUID, _Page]) -> str:
    """Only the links you have accepted, as the app shows them."""
    lines = [
        f"- {LINK_WORDS[link.kind]}: {_link(page, link, pages)}{_mark(link)}"
        for link in export.graph.links
        if link.from_note_id == page.note.id
        and link.review_state is ReviewState.ACCEPTED
    ]
    return "\n".join(["## Links", "", *lines]) if lines else ""


def _mark(link: Link) -> str:
    return " (found by AI)" if link.origin is Origin.AI else ""


def _link(page: _Page, link: Link, pages: Mapping[UUID, _Page]) -> str:
    target = pages.get(link.to_note_id)
    if target is None:
        return "*removed note*"
    address = quote(relpath(target.path, page.path.split("/")[0]))
    return f"[{escape(target.name or 'Untitled')}]({address})"
