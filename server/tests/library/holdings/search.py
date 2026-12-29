"""Search by meaning. Its numbers can be made again, so they are not exported."""

from sonder.search import embedding_tables
from tests.library.holdings import Holding

# The worker makes them again as it starts.
HOLDING = Holding(
    left_out=frozenset({embedding_tables.PassageEmbeddingRow.__tablename__})
)
