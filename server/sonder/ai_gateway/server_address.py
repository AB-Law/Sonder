"""Reads the address of a model server that someone typed. No network."""

from pydantic import HttpUrl, TypeAdapter, ValidationError

from sonder.ai_gateway.local_models import is_own
from sonder.ai_gateway.schemas import BadAddressError

_URL = TypeAdapter(HttpUrl)
# How a person names their own computer. Inside Docker it has another name.
_LOOPBACK = frozenset({"localhost", "127.0.0.1", "[::1]"})


def read_address(typed: str) -> HttpUrl:
    """The address without a final "/v1". Raises BadAddressError.

    An address outside your own computer and network must use https.
    """
    try:
        url = _URL.validate_python(typed.strip())
    except ValidationError:
        raise BadAddressError from None
    if url.username or url.password or url.query or url.fragment:
        raise BadAddressError
    if is_outside(url) and url.scheme != "https":
        raise BadAddressError
    return _URL.validate_python(str(url).rstrip("/").removesuffix("/v1"))


def plain(url: HttpUrl) -> str:
    return str(url).rstrip("/")


def is_outside(url: HttpUrl) -> bool:
    return not is_own(url.host or "")


def reached(url: HttpUrl, host_alias: str) -> HttpUrl:
    """Where the program connects for an address on "localhost"."""
    host = url.host or ""
    if not host_alias or host not in _LOOPBACK:
        return url
    return _URL.validate_python(str(url).replace(host, host_alias, 1))
