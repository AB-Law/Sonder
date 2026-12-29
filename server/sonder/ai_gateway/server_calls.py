"""Calls to a model server that someone chose. Shared by the message types."""

import httpx2
from pydantic import BaseModel, HttpUrl, SecretStr

from sonder.ai_gateway.local_models import check_local_address, check_local_model
from sonder.ai_gateway.ollama import TIMEOUT, TRY_LATER, ollama_client, post
from sonder.ai_gateway.schemas import KeyRejectedError, ModelUnavailableError
from sonder.ai_gateway.server_address import plain

REJECTED_KEY = frozenset({401, 403})
BUSY = 429


def checked(url: HttpUrl, model: str, *, outside: bool) -> tuple[str, str]:
    """Raises a NotLocal error, unless the server is meant to be outside."""
    if outside:
        return plain(url).removesuffix("/v1"), model
    address = check_local_address(url).rstrip("/").removesuffix("/v1")
    return address, check_local_model(model)


async def send(
    url: str,
    path: str,
    body: BaseModel,
    headers: dict[str, str],
    transport: httpx2.AsyncBaseTransport | None,
) -> bytes:
    """Raises ModelUnavailableError or KeyRejectedError. Redirects fail."""
    async with ollama_client(url, TIMEOUT, transport) as client:
        client.headers.update(headers)
        response = await post(client, path, body)
    check_reply(response)
    return response.content


def check_reply(response: httpx2.Response) -> None:
    if response.status_code in REJECTED_KEY:
        raise KeyRejectedError
    if response.status_code in TRY_LATER or response.status_code == BUSY:
        raise ModelUnavailableError
    response.raise_for_status()


def bearer(key: SecretStr | None) -> dict[str, str]:
    return {} if key is None else {"authorization": f"Bearer {key.get_secret_value()}"}
