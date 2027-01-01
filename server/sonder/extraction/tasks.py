"""The AI tasks this copy of Sonder runs on notes."""

import httpx2

from sonder.database.service import Database
from sonder.extraction.connecting import FindConnections
from sonder.extraction.contradicting import FindContradictions
from sonder.extraction.embedding import EmbedNote
from sonder.extraction.linking import ReadAndLink
from sonder.extraction.relating import RelateNotes
from sonder.extraction.schemas import NoteTask
from sonder.extraction.viewing import FindViews
from sonder.settings import Settings
from sonder.spaces.about_service import models_knowing_spaces


def note_tasks(
    database: Database,
    settings: Settings,
    transport: httpx2.AsyncBaseTransport | None = None,
) -> tuple[NoteTask, ...]:
    """A feature adds its task here. The transport is for tests."""
    models = models_knowing_spaces(database, settings, transport)
    return (
        ReadAndLink(database, models),
        EmbedNote(database, models),
        # After the two above: it compares what they kept.
        RelateNotes(database, models),
        # It goes by the topics the first one found.
        FindViews(database, models),
        # It goes by the numbers the second one kept.
        FindContradictions(database, models),
        # Last: it goes by what the others found.
        FindConnections(database, models),
    )
