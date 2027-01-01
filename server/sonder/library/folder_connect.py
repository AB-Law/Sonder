"""Once every note is in, gives each new one its links, tags, type and fields.

Everything here can be done twice with the same result, so a run that was
stopped does it again. Only notes this run added are touched.
"""

import asyncio
import logging
from uuid import UUID, uuid5
from zipfile import ZipInfo

from sonder.database.service import Database
from sonder.graph.service import LinkError, Links, NewLink
from sonder.library import folder_import_repository as repository
from sonder.library.folder_import_schemas import ImportReport, Missing, MissingKind
from sonder.library.folder_note import FileNote, file_note
from sonder.library.folder_plan import Plan
from sonder.library.folder_properties import Properties
from sonder.library.folder_refs import Contents, References
from sonder.library.folder_tally import Run, fingerprint, with_missing
from sonder.library.folder_zip import UnreadableFileError, markdown_entries, read_file
from sonder.notes.incoming_service import linked_from
from sonder.notes.service import NoteError

logger = logging.getLogger(__name__)


class Connecting:
    def __init__(
        self, database: Database, run: Run, contents: Contents, plan: Plan
    ) -> None:
        self._database = database
        self._run = run
        self._contents = contents
        self._links = Links(database)
        self._properties = Properties(database, run.owner, plan.samples)

    async def connect(self, report: ImportReport) -> ImportReport:
        """The report, with what could not be brought along."""
        for entry in markdown_entries(self._contents.archive):
            report = with_missing(report, await self._file(entry))
        return report

    async def _file(self, entry: ZipInfo) -> list[Missing]:
        note_id = await self._added(entry.filename)
        if note_id is None:
            return []
        try:
            file = await asyncio.to_thread(read_file, self._contents.archive, entry)
        except UnreadableFileError:
            return []
        refs = References(self._contents, file.path)
        choices = self._run.choices
        found = file_note(file.path, file.text, file.zipped_at, choices, refs)
        await self._link(note_id, found, refs)
        lost = await self._properties.give(note_id, found.labels)
        missing = [(kind, what) for what, kind in refs.missing.items()]
        missing += [(MissingKind.FIELD, name) for name in lost]
        return [
            Missing(path=file.path, note_id=note_id, kind=kind, what=what)
            for kind, what in missing
        ]

    async def _added(self, path: str) -> UUID | None:
        """The note this run made of the file, if it made one."""
        async with self._database.transaction() as session:
            row = await repository.by_path(session, self._run.owner, fingerprint(path))
        if row is None or row.run_id != self._run.run_id or not row.added:
            return None
        return row.note_id

    async def _link(self, note_id: UUID, found: FileNote, refs: References) -> None:
        """The links in the text, then those an export lists at the end."""
        owner = self._run.owner
        try:
            linked = await linked_from(self._database, owner, note_id)
        except NoteError:
            return
        wanted = [
            NewLink(
                link_id=uuid5(note_id, f"{passage}:{target}"),
                from_note_id=note_id,
                to_note_id=target,
                passage_id=passage,
            )
            for target, passage in linked.items()
        ]
        for listed in found.read.links:
            # What AI found is not yours to have made: it is left out.
            to = None if listed.found_by_ai else refs.note(listed.target)
            if to is not None:
                wanted.append(
                    NewLink(
                        link_id=uuid5(note_id, f"{listed.kind}:{to.note_id}"),
                        from_note_id=note_id,
                        to_note_id=UUID(to.note_id),
                        kind=listed.kind,
                    )
                )
        for new in wanted:
            try:
                await self._links.create(owner, new)
            except (LinkError, NoteError) as error:
                # Only the kind of error: a message could hold the writing.
                logger.warning("A link was not made: %s", type(error).__name__)
