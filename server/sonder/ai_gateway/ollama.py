"""A model run by Ollama on your own computer."""

import httpx2
from pydantic import BaseModel, HttpUrl

from sonder.ai_gateway.local_models import check_local_address, check_local_model
from sonder.ai_gateway.ollama_messages import (
    ChatReply,
    ChatRequest,
    Message,
    ShowReply,
    ShowRequest,
)
from sonder.ai_gateway.providers import Prompt, Reply, instructions, json_shape
from sonder.ai_gateway.schemas import (
    THINKING_OFF,
    LocalState,
    ModelUnavailableError,
    NotLocalModelError,
    Usage,
)

# Loading a model for the first time, then reading a long note, takes minutes.
TIMEOUT = httpx2.Timeout(600, connect=5)
# A person is waiting for the answer.
STATUS_TIMEOUT = httpx2.Timeout(5, connect=2)
# Not downloaded yet, or busy. The job should wait rather than fail.
NOT_DOWNLOADED = 404
TRY_LATER = frozenset({NOT_DOWNLOADED, 502, 503})


class OllamaProvider:
    """Raises a NotLocal error for a model or address that is not your own."""

    def __init__(
        self,
        url: HttpUrl,
        model: str,
        transport: httpx2.AsyncBaseTransport | None = None,
        *,
        thinking: str = THINKING_OFF,
    ) -> None:
        self._url = check_local_address(url)
        self._model = check_local_model(model)
        # False is off. A model may name its own levels, such as "low".
        self._think: bool | str = False if thinking == THINKING_OFF else thinking
        self._transport = transport

    @property
    def model(self) -> str:
        return self._model

    @property
    def price(self) -> None:
        return None

    async def complete(self, prompt: Prompt) -> Reply:
        async with self._client(TIMEOUT) as client:
            await check_runs_here(client, self._model)
            return await self._chat(client, prompt)

    async def state(self) -> LocalState:
        """Whether it can be used now. No text is sent."""
        try:
            async with self._client(STATUS_TIMEOUT) as client:
                response = await post(
                    client, "/api/show", ShowRequest(model=self._model)
                )
        except (ModelUnavailableError, httpx2.TimeoutException):
            return LocalState.OFF
        if response.status_code == NOT_DOWNLOADED:
            return LocalState.NO_MODEL
        if not response.is_success:
            return LocalState.OFF
        shown = ShowReply.model_validate_json(response.content)
        if shown.remote_model or shown.remote_host:
            return LocalState.NOT_LOCAL
        return LocalState.RUNNING

    def _client(self, timeout: httpx2.Timeout) -> httpx2.AsyncClient:
        return ollama_client(self._url, timeout, self._transport)

    async def _chat(self, client: httpx2.AsyncClient, prompt: Prompt) -> Reply:
        # ":local" makes Ollama itself refuse to pass the text to its cloud.
        request = _chat_request(f"{self._model}:local", prompt, self._think)
        response = await post(client, "/api/chat", request)
        if response.status_code in TRY_LATER:
            raise ModelUnavailableError
        response.raise_for_status()
        reply = ChatReply.model_validate_json(response.content)
        usage = Usage(
            input_tokens=reply.prompt_eval_count, output_tokens=reply.eval_count
        )
        return Reply(answer=reply.message.content, usage=usage)


def ollama_client(
    url: str,
    timeout: httpx2.Timeout,
    transport: httpx2.AsyncBaseTransport | None,
) -> httpx2.AsyncClient:
    # trust_env is off so that a proxy setting cannot carry text elsewhere.
    return httpx2.AsyncClient(
        base_url=url, timeout=timeout, transport=transport, trust_env=False
    )


async def check_runs_here(client: httpx2.AsyncClient, model: str) -> None:
    """A cloud model can be renamed to an approved name, so ask Ollama."""
    response = await post(client, "/api/show", ShowRequest(model=model))
    if not response.is_success:
        raise ModelUnavailableError
    shown = ShowReply.model_validate_json(response.content)
    # Other programs answer 200 to what they do not know, with an error.
    if shown.error:
        raise ModelUnavailableError
    if shown.remote_model or shown.remote_host:
        raise NotLocalModelError


async def post(
    client: httpx2.AsyncClient, path: str, body: BaseModel
) -> httpx2.Response:
    """Raises ModelUnavailableError when Ollama is off or stops part way."""
    try:
        sent = body.model_dump(mode="json", exclude_none=True)
        return await client.post(path, json=sent)
    except (httpx2.ConnectTimeout, httpx2.NetworkError, httpx2.RemoteProtocolError):
        raise ModelUnavailableError from None


def _chat_request(model: str, prompt: Prompt, think: bool | str) -> ChatRequest:
    return ChatRequest(
        model=model,
        messages=(
            Message(role="system", content=instructions(prompt)),
            Message(role="user", content=prompt.passages()),
        ),
        format=json_shape(prompt),
        think=think,
    )
