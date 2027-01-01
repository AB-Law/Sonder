"""Checks who may read the text, calls one model and records the call."""

from collections.abc import Mapping
from uuid import UUID

from pydantic import BaseModel, ValidationError

from sonder.accounts.service import AccountId
from sonder.ai_gateway import prices, repository, spending
from sonder.ai_gateway.providers import (
    Background,
    Embedder,
    Exchange,
    Prompt,
    Provider,
    Reply,
    Vectors,
)
from sonder.ai_gateway.question_schemas import Answered, QuestionRequest
from sonder.ai_gateway.routing import place_asked, place_for
from sonder.ai_gateway.schemas import (
    AiCall,
    AiRequest,
    CallResult,
    CapReachedError,
    Embeddings,
    Frozen,
    InvalidAnswerError,
    KeyRejectedError,
    ModelFailedError,
    ModelTimeoutError,
    ModelUnavailableError,
    Place,
    QueryEmbedding,
    UnpricedModelError,
    UnreadablePassageError,
    Usage,
)
from sonder.ai_gateway.tables import AiCallRow
from sonder.database.service import Database
from sonder.notes.service import ReadableParagraph, readable_paragraphs


class AiGateway:
    """The one way to a model. A place with no provider is never used."""

    # All that a gateway can be given, and most of it is optional.
    def __init__(  # noqa: PLR0913
        self,
        database: Database,
        providers: Mapping[Place, Provider],
        embedder: Embedder | None = None,
        *,
        stays_in_cloud: bool = False,
        uncounted_cloud: bool = False,
        background: Background | None = None,
    ) -> None:
        self._database = database
        self._providers = dict(providers)
        # Apart from the providers, so that no rule can send its text to a cloud.
        self._embedder = embedder
        # Refuse, rather than read locally, what the cap leaves no room for.
        self._stays_in_cloud = stays_in_cloud
        # A server you chose has no known price, so the cap does not cover it.
        self._uncounted_cloud = uncounted_cloud
        self._background = background

    async def ask[Answer: BaseModel](
        self, owner: AccountId, request: AiRequest, shape: type[Answer]
    ) -> Answer:
        """Raises a GatewayError. Privacy is checked now, not when queued."""
        paragraphs = await self._read(owner, request.passages)
        place = place_for([p.level for p in paragraphs], self._providers.keys())
        prompt = Prompt(
            task=request.task,
            texts=tuple(p.text for p in paragraphs),
            shape=shape,
            about=await self._about(owner, request.passages),
        )
        return await self._call(owner, place, prompt, shape)

    async def ask_question[Answer: BaseModel](
        self, owner: AccountId, request: QuestionRequest, shape: type[Answer]
    ) -> Answered[Answer]:
        """Answers where asked, or raises a GatewayError. Never anywhere else."""
        earlier = [key for turn in request.earlier for key in turn.built_from]
        built_from = tuple(dict.fromkeys((*request.passages, *earlier)))
        # Read together, so every level is from the same moment.
        paragraphs = await self._read(owner, built_from)
        levels = [p.level for p in paragraphs]
        place = place_asked(levels, request.place, self._providers.keys())
        prompt = Prompt(
            task=request.task,
            # The new paragraphs come first. The earlier ones only set the privacy.
            texts=tuple(p.text for p in paragraphs[: len(set(request.passages))]),
            shape=shape,
            question=request.question,
            about=await self._about(owner, request.passages),
            earlier=tuple(
                Exchange(question=turn.question, answer=turn.answer)
                for turn in request.earlier
            ),
        )
        answer = await self._call(owner, place, prompt, shape, fixed=True)
        model = self._providers[place].model
        return Answered(answer=answer, place=place, model=model, built_from=built_from)

    async def embed(self, owner: AccountId, request: AiRequest) -> Embeddings:
        """Always on your own computer. Raises a GatewayError."""
        paragraphs = await self._read(owner, request.passages)
        embedder = self._embedder
        # Only "local" is ever offered, so this refuses "no AI" or a missing model.
        place_for(
            [p.level for p in paragraphs], () if embedder is None else (Place.LOCAL,)
        )
        if embedder is None:
            raise ModelUnavailableError
        texts = tuple(p.text for p in paragraphs)
        reply = await self._vectors(owner, request.task, embedder, texts)
        keys = dict.fromkeys(request.passages)
        return Embeddings(
            model=embedder.model,
            vectors=dict(zip(keys, reply.vectors, strict=True)),
        )

    async def embed_query(self, owner: AccountId, words: str) -> QueryEmbedding:
        """For words typed into search. They stay on your own computer too."""
        embedder = self._embedder
        if embedder is None:
            raise ModelUnavailableError
        reply = await self._vectors(owner, "search_notes", embedder, (words,))
        return QueryEmbedding(model=embedder.model, vector=reply.vectors[0])

    async def _vectors(
        self,
        owner: AccountId,
        task: str,
        embedder: Embedder,
        texts: tuple[str, ...],
    ) -> Vectors:
        """Calls the model and records it. One vector per text, all one size."""
        row = AiCallRow(
            task=task,
            model=embedder.model,
            place=Place.LOCAL.value,
            result=CallResult.FAILED.value,
            **Usage().model_dump(),
        )
        try:
            reply = await embedder.embed(texts)
        except ModelUnavailableError:
            raise
        except Exception:
            await self._add(owner, row)
            raise ModelFailedError from None
        sizes = {len(vector) for vector in reply.vectors}
        usable = len(reply.vectors) == len(texts) and len(sizes) == 1 and 0 not in sizes
        result = CallResult.ANSWERED if usable else CallResult.INVALID_ANSWER
        row.result = result.value
        row.input_tokens = reply.usage.input_tokens
        await self._add(owner, row)
        if not usable:
            raise InvalidAnswerError
        return reply

    async def calls(self, owner: AccountId) -> tuple[AiCall, ...]:
        """The record of the owner's calls, oldest first."""
        async with self._database.transaction() as session:
            return await repository.all_of(session, owner)

    async def _about(
        self, owner: AccountId, passages: tuple[tuple[UUID, UUID], ...]
    ) -> tuple[str, ...]:
        """It goes where the passages go, so a cloud gets it only with text
        that a cloud may read.
        """
        if self._background is None:
            return ()
        return await self._background(owner, {note for note, _ in passages})

    async def _read(
        self, owner: AccountId, passages: tuple[tuple[UUID, UUID], ...]
    ) -> list[ReadableParagraph]:
        keys = list(dict.fromkeys(passages))
        found = await readable_paragraphs(self._database, owner, keys)
        if len(found) != len(keys):
            raise UnreadablePassageError
        return [found[key] for key in keys]

    async def _call[Answer: BaseModel](
        self,
        owner: AccountId,
        place: Place,
        prompt: Prompt,
        shape: type[Answer],
        *,
        fixed: bool = False,
    ) -> Answer:
        asked = _Call(owner=owner, place=place, prompt=prompt, fixed=fixed)
        call = await self._booked(asked)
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
        if call.place is not Place.CLOUD or self._uncounted_cloud:
            return call
        provider = self._providers[Place.CLOUD]
        if provider.price is not None:
            reserved = await spending.reserve(
                self._database, call.owner, provider.model, provider.price, call.prompt
            )
            if reserved:
                return call.model_copy(update={"reserved": reserved})
        return call.model_copy(update={"place": self._instead_of_cloud(call)})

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

    def _instead_of_cloud(self, call: "_Call") -> Place:
        stays = self._stays_in_cloud or call.fixed
        if Place.LOCAL in self._providers and not stays:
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
        await self._add(call.owner, row)

    async def _add(self, owner: AccountId, row: AiCallRow) -> None:
        async with self._database.transaction() as session:
            repository.add(session, owner, row)


class _Call(Frozen):
    owner: AccountId
    place: Place
    prompt: Prompt
    # The caller chose the place, so no other one will do.
    fixed: bool = False
    # The row written before a cloud call was made.
    reserved: UUID | None = None
