"""Locks API keys with a secret kept in a file.

The file is outside the database and outside backups, so neither one alone
gives anyone a key.
"""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from cryptography.fernet import Fernet, InvalidToken
from pydantic import SecretStr

from sonder.ai_gateway.schemas import KeyUnreadableError


class KeyVault:
    def __init__(self, secret_file: Path) -> None:
        self._file = secret_file

    def lock(self, key: SecretStr) -> bytes:
        """Makes the secret file the first time. Raises KeyUnreadableError."""
        self._create_if_missing()
        return self._fernet().encrypt(key.get_secret_value().encode())

    def unlock(self, locked: bytes) -> SecretStr:
        """Raises KeyUnreadableError when the secret is gone or has changed."""
        try:
            return SecretStr(self._fernet().decrypt(locked).decode())
        except InvalidToken:
            raise KeyUnreadableError from None

    def _fernet(self) -> Fernet:
        try:
            return Fernet(self._file.read_bytes().strip())
        except (OSError, ValueError):
            raise KeyUnreadableError from None

    def _create_if_missing(self) -> None:
        if self._file.exists():
            return
        self._file.parent.mkdir(parents=True, exist_ok=True)
        # Written aside, then linked into place, so the API and the worker
        # cannot replace each other's secret or read half of one.
        with NamedTemporaryFile(dir=self._file.parent) as new:
            new.write(Fernet.generate_key())
            new.flush()
            try:
                os.link(new.name, self._file)
            except FileExistsError:
                return
