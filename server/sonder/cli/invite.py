"""Invite one person to a hosted server: `python -m sonder.cli.invite`.

The code works for one sign-up and lasts 7 days, or `--days <number>`.
"""

import asyncio
import sys
from datetime import timedelta

from pydantic import SecretStr
from sqlalchemy.exc import SQLAlchemyError

from sonder.accounts.invitations_service import INVITATION_LASTS, Invitations
from sonder.database.service import Database
from sonder.settings import Settings

MOST_DAYS = 30
USAGE = f"This command only takes --days <number>, from 1 to {MOST_DAYS}."
NOT_HOSTED = "Only a hosted server takes invitations. Set SONDER_HOSTED=true."
NO_DATABASE = "The database did not answer. Check that it is running, then try again."


def _lasting(arguments: list[str]) -> timedelta | None:
    """None if the arguments are not understood."""
    match arguments:
        case []:
            return INVITATION_LASTS
        case ["--days", days] if days.isdecimal() and 1 <= int(days) <= MOST_DAYS:
            return timedelta(days=int(days))
        case _:
            return None


async def _make(database: Database, lasts: timedelta) -> SecretStr:
    try:
        return await Invitations(database).make(lasts)
    finally:
        await database.close()


def run(settings: Settings, lasts: timedelta = INVITATION_LASTS) -> int:
    """Returns the exit status: 0 only if an invitation was made."""
    if not settings.hosted:
        print(NOT_HOSTED, file=sys.stderr)
        return 1
    try:
        code = asyncio.run(_make(Database(settings.database_url), lasts))
    except SQLAlchemyError:
        print(NO_DATABASE, file=sys.stderr)
        return 1
    print(f"Invitation code: {code.get_secret_value()}")
    print("Or send this after the address of your Sonder:")
    print(f"/#invitation={code.get_secret_value()}")
    print(f"It works once and lasts {lasts.days} days. It is not shown again.")
    return 0


def main(arguments: list[str]) -> int:
    lasts = _lasting(arguments)
    if lasts is None:
        print(USAGE, file=sys.stderr)
        return 2
    return run(Settings(), lasts)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
