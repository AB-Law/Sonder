"""Public: the few connections of the "Me" page that Home shows. See home.md."""

from sonder.accounts.service import AccountId
from sonder.database.service import Database
from sonder.graph.connection_service import (
    Connection,
    Connections,
    ConnectionState,
)
from sonder.graph.schemas import Frozen
from sonder.notes.service import PrivacyLevel

SHOWN = 3


class HomeConnections(Frozen):
    connections: tuple[Connection, ...]


class TopConnections:
    """It finds nothing itself: it reads what "Me" already holds."""

    def __init__(self, database: Database) -> None:
        self._connections = Connections(database)

    async def of(self, owner: AccountId, local_runs: bool) -> HomeConnections:
        """The newest not rejected. `local_runs`: AI on this computer is on.

        Without it "Me" offers nothing new from private notes, so neither does
        Home. What you kept stays.
        """
        shown = tuple(
            one
            for one in await self._connections.listed(owner)
            if local_runs
            or one.state is ConnectionState.KEPT
            or one.level is not PrivacyLevel.LOCAL_ONLY
        )
        return HomeConnections(connections=shown[:SHOWN])
