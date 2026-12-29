"""Which models and addresses count as local. No database and no AI calls.

Anything not named here counts as cloud, so that private text never goes to it.
"""

import re
from ipaddress import ip_address

from pydantic import HttpUrl

from sonder.ai_gateway.schemas import NotLocalAddressError, NotLocalModelError

# Exact Ollama names. A name with another tag, such as "-cloud", is not on it.
DEFAULT_LOCAL_MODEL = "gemma4:12b"
APPROVED_LOCAL_MODELS = frozenset({DEFAULT_LOCAL_MODEL, "gpt-oss:20b"})
# Turns text into numbers, for search by meaning. It cannot answer questions.
EMBEDDING_MODEL = "bge-m3"

# Names for this computer that do not look like a private address.
THIS_COMPUTER = frozenset({"localhost", "host.docker.internal"})
# A name with no dot, such as a Docker service, cannot be a site on the internet.
ONE_WORD = re.compile(r"(?!0x)[a-z][a-z0-9_-]*")


def check_local_model(
    model: str, approved: frozenset[str] = APPROVED_LOCAL_MODELS
) -> str:
    """The name, if it is an approved local model. Raises NotLocalModelError."""
    if model not in approved:
        raise NotLocalModelError
    return model


def check_local_address(url: HttpUrl) -> str:
    """The address, if it is on your own computer or network."""
    host = (url.host or "").strip("[]")
    if not _is_own(host):
        raise NotLocalAddressError
    return str(url)


def _is_own(host: str) -> bool:
    if host in THIS_COMPUTER or ONE_WORD.fullmatch(host):
        return True
    try:
        return ip_address(host).is_private
    except ValueError:
        return False
