"""The AI gateway. None of its tables is exported."""

from sonder.ai_gateway import server_tables, setting_tables, tables
from tests.library.holdings import Holding

HOLDING = Holding(
    left_out=frozenset(
        {
            # Spending on this copy, which holds none of the writing.
            tables.AiCallRow.__tablename__,
            # A key never leaves Sonder, and the cloud model is chosen with it.
            setting_tables.AiSettingRow.__tablename__,
            setting_tables.AiKeyRow.__tablename__,
            # May hold a key, and belongs to this computer.
            server_tables.AiServerRow.__tablename__,
        }
    )
)
