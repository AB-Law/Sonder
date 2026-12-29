"""What each cloud model costs, and so what one call costs. No database.

A dollar per million tokens is a millionth of a dollar per token, so prices are
kept as millionths of a dollar per million tokens to stay in whole numbers.
Checked dates and sources are in cloud-models.md.
"""

import json

from sonder.ai_gateway.schemas import Frozen, Usage

MILLION = 1_000_000
# The longest answer a cloud model is asked for. It bounds the cost of a call.
MAX_ANSWER_TOKENS = 16_000
# Room for what a company adds around the text it is sent.
EXTRA_INPUT_TOKENS = 2_000


class Rate(Frozen):
    """Millionths of a dollar for a million tokens."""

    input: int
    output: int


class Price(Frozen):
    normal: Rate
    # A dearer rate for a whole call with more input tokens than `long_over`.
    long_over: int | None = None
    long: Rate | None = None

    def cost(self, input_tokens: int, output_tokens: int) -> int:
        """In millionths of a dollar, rounded up."""
        rate = self.normal
        if self.long and self.long_over and input_tokens > self.long_over:
            rate = self.long
        total = input_tokens * rate.input + output_tokens * rate.output
        return -(-total // MILLION)


def _flat(input_rate: int, output_rate: int) -> Price:
    return Price(normal=Rate(input=input_rate, output=output_rate))


# A model that is not listed here is not used: its cost could not be capped.
PRICES = {
    "claude-haiku-5-5": Price(
        normal=Rate(input=100_000, output=500_000),
        long_over=100_000,
        long=Rate(input=500_000, output=2_500_000),
    ),
    "claude-haiku-4-5": _flat(1_000_000, 5_000_000),
    "claude-sonnet-5": _flat(2_000_000, 10_000_000),
    "claude-sonnet-5-5": _flat(2_000_000, 10_000_000),
    "claude-sonnet-5-6": _flat(2_000_000, 10_000_000),
    "claude-opus-5": _flat(5_000_000, 25_000_000),
    "claude-opus-5-5": _flat(4_000_000, 20_000_000),
    "claude-opus-5-6": _flat(4_000_000, 20_000_000),
    "claude-fable-5-2": _flat(8_000_000, 40_000_000),
    "gpt-6-luna": Price(
        normal=Rate(input=100_000, output=500_000),
        long_over=272_000,
        long=Rate(input=200_000, output=750_000),
    ),
}


def estimate(price: Price, sent: tuple[str, ...]) -> int:
    """The most a call that sends these strings can cost.

    A token is at least one byte, so the bytes are never fewer than the tokens.
    """
    size = sum(len(json.dumps(part).encode()) for part in sent)
    return price.cost(size + EXTRA_INPUT_TOKENS, MAX_ANSWER_TOKENS)


def actual(price: Price, usage: Usage) -> int | None:
    """None when the company did not say how much was used."""
    if not usage.input_tokens and not usage.output_tokens:
        return None
    return price.cost(usage.input_tokens, usage.output_tokens)


def prices_of(model: str) -> Price | None:
    return PRICES.get(model)
