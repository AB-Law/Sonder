"""A pretend model for tests. It answers as told and keeps what it was sent."""

from sonder.ai_gateway.prices import PRICES, Price
from sonder.ai_gateway.providers import Prompt, Reply
from sonder.ai_gateway.schemas import Usage


class StandInProvider:
    def __init__(
        self,
        model: str,
        answer: str = "{}",
        price: Price | None = PRICES["claude-haiku-5-5"],
    ) -> None:
        self._price = price
        self._model = model
        self._answer = answer
        self.received: list[Prompt] = []

    @property
    def model(self) -> str:
        return self._model

    @property
    def price(self) -> Price | None:
        return self._price

    async def complete(self, prompt: Prompt) -> Reply:
        self.received.append(prompt)
        usage = Usage(input_tokens=sum(len(text.split()) for text in prompt.texts))
        return Reply(answer=self._answer, usage=usage)
