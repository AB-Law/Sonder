"""Embeddings from Ollama on your own computer. No cloud company has one here."""

import httpx2
from pydantic import HttpUrl

from sonder.ai_gateway.local_models import (
    EMBEDDING_MODEL,
    check_local_address,
)
from sonder.ai_gateway.ollama import (
    TIMEOUT,
    TRY_LATER,
    check_runs_here,
    ollama_client,
    post,
)
from sonder.ai_gateway.ollama_messages import EmbedReply, EmbedRequest
from sonder.ai_gateway.providers import Vectors
from sonder.ai_gateway.schemas import (
    ModelUnavailableError,
    NotLocalModelError,
    Usage,
)


class OllamaEmbedder:
    """Raises a NotLocal error for a model or address that is not your own."""

    def __init__(
        self,
        url: HttpUrl,
        transport: httpx2.AsyncBaseTransport | None = None,
        model: str = EMBEDDING_MODEL,
    ) -> None:
        self._url = check_local_address(url)
        if model != EMBEDDING_MODEL:
            raise NotLocalModelError
        self._model = model
        self._transport = transport

    @property
    def model(self) -> str:
        return self._model

    async def embed(self, texts: tuple[str, ...]) -> Vectors:
        async with ollama_client(self._url, TIMEOUT, self._transport) as client:
            await check_runs_here(client, self._model)
            # ":local" makes Ollama itself refuse to pass the text to its cloud.
            request = EmbedRequest(model=f"{self._model}:local", input=texts)
            response = await post(client, "/api/embed", request)
        if response.status_code in TRY_LATER:
            raise ModelUnavailableError
        response.raise_for_status()
        reply = EmbedReply.model_validate_json(response.content)
        usage = Usage(input_tokens=reply.prompt_eval_count)
        return Vectors(vectors=reply.embeddings, usage=usage)
