"""The secret file that locks API keys."""

from pathlib import Path

import pytest
from pydantic import SecretStr

from sonder.ai_gateway.service import KeyUnreadableError, KeyVault

KEY = SecretStr("sk-pretend-0123456789-abcd")


def test_a_key_is_locked_and_only_this_secret_unlocks_it(tmp_path: Path) -> None:
    secret_file = tmp_path / "secret" / "ai-keys.key"

    locked = KeyVault(secret_file).lock(KEY)

    assert KEY.get_secret_value().encode() not in locked
    assert KeyVault(secret_file).unlock(locked).get_secret_value() == (
        KEY.get_secret_value()
    )
    assert secret_file.stat().st_mode & 0o077 == 0
    assert list(secret_file.parent.iterdir()) == [secret_file]
    other = KeyVault(tmp_path / "other.key")
    other.lock(KEY)
    with pytest.raises(KeyUnreadableError):
        other.unlock(locked)


def test_a_missing_secret_is_not_made_again_to_read(tmp_path: Path) -> None:
    secret_file = tmp_path / "ai-keys.key"
    locked = KeyVault(secret_file).lock(KEY)
    secret_file.unlink()

    with pytest.raises(KeyUnreadableError):
        KeyVault(secret_file).unlock(locked)

    assert not secret_file.exists()


def test_the_secret_is_made_once(tmp_path: Path) -> None:
    secret_file = tmp_path / "ai-keys.key"
    KeyVault(secret_file).lock(KEY)
    first = secret_file.read_bytes()

    KeyVault(secret_file).lock(KEY)

    assert secret_file.read_bytes() == first
