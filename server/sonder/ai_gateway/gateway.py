"""Checks who may read the text, calls one model and records the call."""

from collections.abc import Mapping
from uuid import UUID

from pydantic import BaseModel, ValidationError

from sonder.accounts.service import AccountId
from sonder.ai_gateway import prices, repository, spending
from sonder.ai_gateway.providers import Prompt, Provider, Reply
from sonder.ai_gateway.routing import place_for
from sonder.ai_gateway.schemas import (
    AiCall,
    AiRequest,
    CallResult,
    CapReachedError,
    Frozen,
    InvalidAnswerError,
    KeyRejectedError,
    ModelFailedError,
    ModelTimeoutError,
    ModelUnavailableError,
    Place,
    UnpricedModelError,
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
        call = await self._booked(_Call(owner=owner, place=place, prompt=prompt))
        reply = await self._reply(call)
        try:
            answer = shape.model_validate_json(reply.answer)
        except ValidationError:
            await self._record(
                call, CallResult.INVALID_ANSWER, self._priced(call, reply)
            )
            raise InvalidAnswerError from None
        await self._record(call, CallResult.ANSWERED, self._priced(call, reply))
        return answer

    async def _booked(self, call: "_Call") -> "_Call":
        """A cloud call's cost is reserved first. Without room it stays local."""
        if call.place is not Place.CLOUD:
            return call
        provider = self._providers[Place.CLOUD]
        if provider.price is not None:
            reserved = await spending.reserve(
                self._database, call.owner, provider.model, provider.price, call.prompt
            )
            if reserved:
                return call.model_copy(update={"reserved": reserved})
        return call.model_copy(update={"place": self._instead_of_cloud()})

    async def _reply(self, call: "_Call") -> Reply:
        try:
            return await self._providers[call.place].complete(call.prompt)
        except ModelTimeoutError:
            # It may be charged for, so the reserved cost stays.
            await self._record(call, CallResult.FAILED)
            raise
        except ModelUnavailableError:
            if call.reserved:
                await spending.release(self._database, call.owner, call.reserved)
            raise
        except KeyRejectedError:
            # A refused key is not charged for.
            await self._record(call, CallResult.FAILED, Usage())
            raise
        except Exception:
            await self._record(call, CallResult.FAILED)
            # The cause is dropped: it may quote the text that was sent.
            raise ModelFailedError from None

    def _instead_of_cloud(self) -> Place:
        if Place.LOCAL in self._providers:
            return Place.LOCAL
        if self._providers[Place.CLOUD].price is None:
            raise UnpricedModelError
        raise CapReachedError

    def _priced(self, call: "_Call", reply: Reply) -> Usage | None:
        """None if a company did not say what was used."""
        price = self._providers[call.place].price
        if call.reserved is None or price is None:
            return reply.usage
        cost = prices.actual(price, reply.usage)
        if cost is None:
            return None
        return reply.usage.model_copy(update={"cost_microdollars": cost})

    async def _record(
        self, call: "_Call", result: CallResult, usage: Usage | None = None
    ) -> None:
        """Without a usage, a cloud call keeps the cost that was reserved."""
        if call.reserved:
            await spending.settle(
                self._database, call.owner, call.reserved, result, usage
            )
            return
        row = AiCallRow(
            task=call.prompt.task,
            model=self._providers[call.place].model,
            place=call.place.value,
            result=result.value,
            **(usage or Usage()).model_dump(),
        )
        async with self._database.transaction() as session:
            repository.add(session, call.owner, row)


class _Call(Frozen):
    owner: AccountId
    place: Place
    prompt: Prompt
    # The row written before a cloud call was made.
    reserved: UUID | None = None
