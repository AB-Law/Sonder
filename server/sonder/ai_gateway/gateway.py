"""Checks who may read the text, calls one model and records the call."""

from collections.abc import Mapping

from pydantic import BaseModel, ValidationError

from sonder.accounts.service import AccountId
from sonder.ai_gateway import repository
from sonder.ai_gateway.providers import Prompt, Provider, Reply
from sonder.ai_gateway.routing import place_for
from sonder.ai_gateway.schemas import (
    AiCall,
    AiRequest,
    CallResult,
    InvalidAnswerError,
    KeyRejectedError,
    ModelFailedError,
    ModelUnavailableError,
    Place,
    UnreadablePassageError,
    Usage,
)
from sonder.ai_gateway.tables import AiCallRow
from sonder.database.service import Database
from sonder.notes.service import ReadableParagraph, readable_paragraphs


class AiGateway:
    """The one way to a model. A place with no provider is never used."""

    def __init__(self, database: Database, providers: Mapping[Place, Provider]) -> None:
        self._database = database
        self._providers = dict(providers)

    async def ask[Answer: BaseModel](
        self, owner: AccountId, request: AiRequest, shape: type[Answer]
    ) -> Answer:
        """Raises a GatewayError. Privacy is checked now, not when queued."""
        paragraphs = await self._read(owner, request)
        place = place_for([p.level for p in paragraphs], self._providers.keys())
        prompt = Prompt(
            task=request.task,
            texts=tuple(p.text for p in paragraphs),
            shape=shape,
        )
        return await self._call(owner, place, prompt, shape)

    async def calls(self, owner: AccountId) -> tuple[AiCall, ...]:
        """The record of the owner's calls, oldest first."""
        async with self._database.transaction() as session:
            return await repository.all_of(session, owner)

    async def _read(
        self, owner: AccountId, request: AiRequest
    ) -> list[ReadableParagraph]:
        keys = list(dict.fromkeys(request.passages))
        found = await readable_paragraphs(self._database, owner, keys)
        if len(found) != len(keys):
            raise UnreadablePassageError
        return [found[key] for key in keys]

    async def _call[Answer: BaseModel](
        self, owner: AccountId, place: Place, prompt: Prompt, shape: type[Answer]
    ) -> Answer:
        provider = self._providers[place]
        try:
            reply = await provider.complete(prompt)
        except ModelUnavailableError:
            raise
        except KeyRejectedError:
            await self._record(owner, place, prompt, CallResult.FAILED)
            raise
        except Exception:
            await self._record(owner, place, prompt, CallResult.FAILED)
            # The cause is dropped: it may quote the text that was sent.
            raise ModelFailedError from None
        try:
            answer = shape.model_validate_json(reply.answer)
        except ValidationError:
            await self._record(owner, place, prompt, CallResult.INVALID_ANSWER, reply)
            raise InvalidAnswerError from None
        await self._record(owner, place, prompt, CallResult.ANSWERED, reply)
        return answer

    async def _record(
        self,
        owner: AccountId,
        place: Place,
        prompt: Prompt,
        result: CallResult,
        reply: Reply | None = None,
    ) -> None:
        usage = reply.usage if reply else Usage()
        row = AiCallRow(
            task=prompt.task,
            model=self._providers[place].model,
            place=place.value,
            result=result.value,
            **usage.model_dump(),
        )
        async with self._database.transaction() as session:
            repository.add(session, owner, row)
