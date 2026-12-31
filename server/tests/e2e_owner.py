"""Whose notes a browser test's seed writes to."""

from sonder.accounts.service import AccountId, Accounts
from sonder.database.service import Database


async def only_owner(database: Database) -> AccountId:
    """The account there is now. A test that deletes it makes a new one."""
    return (await Accounts(database).for_command(None)).id
