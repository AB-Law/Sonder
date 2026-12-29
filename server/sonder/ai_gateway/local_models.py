"""Which model names and addresses count as local. No database and no AI calls."""

import re
from ipaddress import ip_address

from pydantic import HttpUrl

from sonder.ai_gateway.schemas import NotLocalAddressError, NotLocalModelError

DEFAULT_LOCAL_MODEL = "gemma4:12b"
# Turns text into numbers, for search by meaning. It cannot answer questions.
EMBEDDING_MODEL = "bge-m3"

# Names for this computer that do not look like a private address.
THIS_COMPUTER = frozenset({"localhost", "host.docker.internal"})
# A name with no dot, such as a Docker service, cannot be a site on the internet.
ONE_WORD = re.compile(r"(?!0x)[a-z][a-z0-9_-]*")


def check_local_model(model: str) -> str:
    """The name, unless it says it is a cloud one. Raises NotLocalModelError.

    Ollama calls its cloud models "name:cloud" or "name:size-cloud".
    """
    tag = model.lower().rpartition(":")[2]
    if ":" in model and (tag == "cloud" or tag.endswith("-cloud")):
        raise NotLocalModelError
    return model


def check_local_address(url: HttpUrl) -> str:
    """The address, if it is on your own computer or network."""
    if not is_own(url.host or ""):
        raise NotLocalAddressError
    return str(url)


def is_own(host: str) -> bool:
    host = host.strip("[]")
    if host in THIS_COMPUTER or ONE_WORD.fullmatch(host):
        return True
    try:
        return ip_address(host).is_private
    except ValueError:
        return False
