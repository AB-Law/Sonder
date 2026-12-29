"""AI reading. Waiting work, rebuilds and dismissed suggestions are not exported."""

from sonder.extraction import rebuild_tables, suggestion_tables, tables
from tests.library.holdings import Holding

# After an import, `python -m sonder.cli.queue_ai` queues it again.
HOLDING = Holding(
    left_out=frozenset(
        {
            tables.AiJobRow.__tablename__,
            suggestion_tables.DismissedSuggestionRow.__tablename__,
            # A new set of AI results is not exported, so nor is how far it got.
            rebuild_tables.RebuildRow.__tablename__,
            rebuild_tables.RebuildNoteRow.__tablename__,
        }
    )
)
