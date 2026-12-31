"""Deletes an account: its rows, and the files kept for it.

It is here because the files are the library's.
"""

import asyncio
import shutil
from pathlib import Path

from pydantic import SecretStr

from sonder.accounts.deletion_service import confirm_password, remove_account
from sonder.accounts.service import AccountId
from sonder.database.service import Database, Job, account_lock, queue_job
from sonder.library.files import ImageFiles
from sonder.library.folder_import_service import waiting_folder

# The job that removes a deleted account's files.
ACCOUNT_REMOVED_JOB = "library.account_removed"


class AccountDeletion:
    def __init__(self, database: Database) -> None:
        self._database = database

    async def delete(self, owner: AccountId, password: SecretStr, address: str) -> None:
        """There is no undo. Raises WrongCredentialsError or TooManyAttemptsError."""
        confirmed = await confirm_password(self._database, owner, password, address)
        async with self._database.transaction() as session:
            await remove_account(session, confirmed)
            # Queued after the account's other jobs are gone, and kept with the
            # rows: a file that cannot be removed now is tried again.
            # The lock makes it wait for a slow job of the account that is running,
            # which could otherwise write a file after the folders are gone.
            arguments = {"owner_id": str(owner)}
            job = Job(ACCOUNT_REMOVED_JOB, arguments, lock=account_lock(owner))
            await queue_job(session, job)


async def remove_account_files(folder: Path, owner: AccountId) -> None:
    """For the worker. Safe to run twice."""
    for kept in (ImageFiles(folder).folder_of(owner), waiting_folder(folder, owner)):
        if await asyncio.to_thread(kept.exists):
            await asyncio.to_thread(shutil.rmtree, kept)
