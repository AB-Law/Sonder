"""Finds what an address written in one file of a zip leads to.

Addresses are read from the file's folder, or else from the top of the zip.
Nothing outside the zip is ever read or fetched.
"""

import posixpath
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import cached_property
from urllib.parse import unquote
from uuid import UUID, uuid5
from zipfile import ZipFile, ZipInfo

from sonder.library.folder_import_schemas import MissingKind
from sonder.library.folder_zip import UnreadableFileError, read_picture
from sonder.library.image_kinds import kind_of
from sonder.library.markdown_words import NoteTarget
from sonder.library.schemas import ImageError, ImageKind

# `https:`, `mailto:` and the like: an address that is not a file of the zip.
_SCHEME = re.compile(r"[a-z][a-z0-9+.-]*:", re.IGNORECASE)
_PICTURE_ENDINGS = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp"})


@dataclass(frozen=True)
class Contents:
    """The zip of one run, and the notes its Markdown files become."""

    archive: ZipFile
    # Every file, by its path.
    entries: Mapping[str, ZipInfo]
    run_id: UUID
    targets: Mapping[str, NoteTarget] = field(default_factory=dict[str, NoteTarget])

    @cached_property
    def by_name(self) -> Mapping[str, list[str]]:
        """Every path of each file name, whatever its letters' case."""
        found: dict[str, list[str]] = {}
        for path in sorted(self.entries, key=lambda p: (p.count("/"), p)):
            found.setdefault(posixpath.basename(path).casefold(), []).append(path)
        return found


@dataclass(frozen=True)
class Picture:
    image_id: UUID
    kind: ImageKind
    entry: ZipInfo


class References:
    """The lookups for one file. It remembers what was found and what was not."""

    def __init__(self, contents: Contents, path: str) -> None:
        self._contents = contents
        self._folder = posixpath.dirname(path)
        self.pictures: dict[UUID, Picture] = {}
        # Each address that led nowhere, as written, and why.
        self.missing: dict[str, MissingKind] = {}

    def note(self, address: str) -> NoteTarget | None:
        written = _file_part(address)
        if written is None or not written.lower().endswith(".md"):
            return None
        for found in self._paths(written):
            target = self._contents.targets.get(found)
            if target is not None:
                return target
        there = any(found in self._contents.entries for found in self._paths(written))
        self.missing[written] = (
            MissingKind.LINK_NOT_IMPORTED if there else MissingKind.LINK
        )
        return None

    def picture(self, address: str) -> str | None:
        """`address` comes already unquoted."""
        if not address or _SCHEME.match(address):
            return None
        entry = next(
            (
                self._contents.entries[found]
                for found in self._paths(address)
                if found in self._contents.entries
            ),
            None,
        )
        if entry is None:
            self.missing[address] = MissingKind.PICTURE
            return None
        try:
            kind = kind_of(read_picture(self._contents.archive, entry))
        except (ImageError, UnreadableFileError):
            self.missing[address] = MissingKind.PICTURE_UNUSABLE
            return None
        # One image for a file of the zip, however many notes show it.
        image_id = uuid5(self._contents.run_id, entry.filename)
        self.pictures[image_id] = Picture(image_id, kind, entry)
        return str(image_id)

    def wiki_note(self, written: str) -> NoteTarget | None:
        """The note a `[[name]]` means. The name may leave out folders and `.md`."""
        name = written.split("#", maxsplit=1)[0].strip()
        if not name:
            return None
        paths = self._named(name if name.lower().endswith(".md") else f"{name}.md")
        targets = (self._contents.targets.get(path) for path in paths)
        found = next((target for target in targets if target is not None), None)
        if found is None:
            self.missing[name] = (
                MissingKind.LINK_NOT_IMPORTED if paths else MissingKind.LINK
            )
        return found

    def wiki_picture(self, written: str) -> str | None:
        """The picture a `![[name]]` means. A note's name gives None."""
        suffix = posixpath.splitext(written)[1].lower()
        if suffix not in _PICTURE_ENDINGS:
            return None
        paths = self._named(written)
        # The leading slash reads it from the top of the zip.
        return self.picture(f"/{paths[0]}" if paths else written)

    def _named(self, written: str) -> list[str]:
        """The paths `written` could mean: as a path, else the nearest of its name."""
        exact = [
            path for path in self._paths(written) if path in self._contents.entries
        ]
        if exact:
            return exact
        wanted = written.casefold().lstrip("/")
        name = posixpath.basename(wanted)
        return [
            path
            for path in self._contents.by_name.get(name, [])
            if f"/{path.casefold()}".endswith(f"/{wanted}")
        ]

    def _paths(self, written: str) -> tuple[str, ...]:
        """Where in the zip this could be. A path that leaves the zip is nowhere."""
        beside = posixpath.join(self._folder, written)
        from_top = written.lstrip("/")
        tried = (from_top,) if written.startswith("/") else (beside, from_top)
        return tuple(posixpath.normpath(path) for path in tried)


def _file_part(address: str) -> str | None:
    """The path of a link to a file, without the place within it."""
    if _SCHEME.match(address):
        return None
    return unquote(address.split("#", maxsplit=1)[0]) or None
