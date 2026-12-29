"""AI reading. The work that notes are waiting for is not exported."""

from sonder.extraction import tables
from tests.library.holdings import Holding

# After an import, `python -m sonder.cli.queue_ai` queues it again.
HOLDING = Holding(left_out=frozenset({tables.AiJobRow.__tablename__}))
