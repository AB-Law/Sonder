"""AI reading. Waiting work and dismissed suggestions are not exported."""

from sonder.extraction import suggestion_tables, tables
from tests.library.holdings import Holding

# After an import, `python -m sonder.cli.queue_ai` queues it again.
HOLDING = Holding(
    left_out=frozenset(
        {
            tables.AiJobRow.__tablename__,
            suggestion_tables.DismissedSuggestionRow.__tablename__,
        }
    )
)
