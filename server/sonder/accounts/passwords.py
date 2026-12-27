"""How passwords are checked and stored. No database here.

Argon2 is deliberately slow, so these block: call them on another thread.
"""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from sonder.accounts.schemas import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    PasswordLengthError,
)

# The library's defaults follow the current recommendation (RFC 9106).
_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def check_new_password(password: str) -> None:
    if not PASSWORD_MIN_LENGTH <= len(password) <= PASSWORD_MAX_LENGTH:
        raise PasswordLengthError


def password_matches(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False
