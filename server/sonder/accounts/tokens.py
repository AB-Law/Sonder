"""The random token that keeps a browser signed in. No database here."""

import hashlib
import secrets
from datetime import timedelta

SIGN_IN_LASTS = timedelta(days=30)


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_hash(token: str) -> bytes:
    """A fast hash is enough: the token is too random to guess."""
    return hashlib.sha256(token.encode()).digest()
