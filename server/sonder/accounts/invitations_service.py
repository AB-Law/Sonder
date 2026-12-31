"""Makes the invitations a hosted server needs to let someone sign up.

Only the command line calls it: whoever can run that already controls the server.
"""

from datetime import timedelta

from pydantic import SecretStr

from sonder.accounts import invitations
from sonder.accounts.tokens import new_token, token_hash
from sonder.database.service import Database

INVITATION_LASTS = timedelta(days=7)


class Invitations:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def make(self, lasts: timedelta = INVITATION_LASTS) -> SecretStr:
        """A new code for one sign-up. It cannot be read again later."""
        code = new_token()
        async with self._database.transaction() as session:
            await invitations.remove_expired(session)
            await invitations.add(session, token_hash(code), lasts)
        return SecretStr(code)
