"""What calls cost. No database."""

from sonder.ai_gateway.prices import PRICES, actual, estimate
from sonder.ai_gateway.service import DEFAULT_CLOUD_MODELS, Usage


def test_every_default_model_has_a_price() -> None:
    assert set(DEFAULT_CLOUD_MODELS.values()) <= set(PRICES)


def test_a_cost_is_rounded_up_and_a_long_call_is_dearer() -> None:
    haiku = PRICES["claude-haiku-5-5"]

    assert haiku.cost(1, 0) == 1
    assert haiku.cost(100_000, 1_000) == 10_500
    assert haiku.cost(100_001, 1_000) == 52_501


def test_the_estimate_is_never_below_the_real_cost() -> None:
    price = PRICES["claude-haiku-5-5"]
    text = "नमस्ते " * 1_000
    # One token a byte and the longest answer is the worst case.
    worst = Usage(input_tokens=len(text.encode()), output_tokens=16_000)

    cost = actual(price, worst)

    assert cost is not None
    assert estimate(price, (text,)) >= cost
    assert actual(price, Usage()) is None
