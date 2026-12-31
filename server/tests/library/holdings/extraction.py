"""AI reading. Waiting work, rebuilds, switches and dismissed cards stay behind."""

from sonder.extraction import rebuild_tables, suggestion_tables, tables, view_tables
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
            # A setting of this copy, like the other AI settings.
            view_tables.ViewSwitchRow.__tablename__,
        }
    )
)
