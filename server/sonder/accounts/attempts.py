"""Limits repeated wrong passwords and wrong invitations.

A try is counted before it is checked, so that many sent at once cannot all get
through. A try that turns out right is taken back.
"""

import hashlib
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.schemas import TooManyAttemptsError
from sonder.accounts.tables import SignInAttemptRow

WINDOW = timedelta(minutes=15)
# The namespace of our advisory locks. The second number names what is counted.
_LOCK_SPACE = 309


@dataclass(frozen=True)
class Limit:
    """How many wrong tries one subject may make within the window."""

    subject: str
    most: int


def password_limits(email: str, address: str) -> tuple[Limit, ...]:
    """A low limit for one place, so a stranger elsewhere cannot lock you out,
    a higher one for the email, so many places cannot keep guessing, and one for
    the place, so it cannot go through email after email."""
    return (
        Limit(f"password {address} {email}", 5),
        Limit(f"password {email}", 50),
        Limit(f"password from {address}", 30),
    )


def invitation_limits(address: str) -> tuple[Limit, ...]:
    return (Limit(f"invitation {address}", 10),)


def _digest(subject: str) -> bytes:
    """What was typed is not stored as it is."""
    return hashlib.sha256(subject.encode()).digest()


async def count_try(session: AsyncSession, limits: tuple[Limit, ...]) -> list[int]:
    """Writes down a try, or refuses it. Gives what to pass to `take_back`.

    Commit straight after, so that the try stays counted if it is wrong.
    """
    await session.execute(
        delete(SignInAttemptRow).where(SignInAttemptRow.at <= func.now() - WINDOW)
    )
    added: list[int] = []
    for limit in limits:
        subject = _digest(limit.subject)
        key = int.from_bytes(subject[:4], signed=True)
        await session.execute(select(func.pg_advisory_xact_lock(_LOCK_SPACE, key)))
        made = await session.scalar(
            select(func.count())
            .select_from(SignInAttemptRow)
            .where(SignInAttemptRow.subject == subject)
        )
        if made is not None and made >= limit.most:
            raise TooManyAttemptsError
        found = await session.scalar(
            insert(SignInAttemptRow)
            .values(subject=subject)
            .returning(SignInAttemptRow.id)
        )
        if found is not None:
            added.append(found)
    return added


async def take_back(session: AsyncSession, tries: list[int]) -> None:
    await session.execute(
        delete(SignInAttemptRow).where(SignInAttemptRow.id.in_(tries))
    )


async def forget(session: AsyncSession, limit: Limit) -> None:
    """Every try counted against it, after it has been proved right."""
    await session.execute(
        delete(SignInAttemptRow).where(
            SignInAttemptRow.subject == _digest(limit.subject)
        )
    )
