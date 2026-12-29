"""Choosing a real model to score. Nothing is called."""

from pathlib import Path

import pytest

from evals.chosen_models import chosen, openai_key
from sonder.ai_gateway.service import NoKeyError, UnpricedModelError


def test_the_key_is_read_from_the_file_and_stays_hidden(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    env = tmp_path / ".env"
    env.write_text("SONDER_DB_PORT=1\nOPENAI_API_KEY=sk-pretend\n", encoding="utf-8")

    key = openai_key(env)

    assert key.get_secret_value() == "sk-pretend"
    assert "pretend" not in repr(key)


def test_without_a_key_it_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(NoKeyError):
        openai_key(tmp_path / ".env")


def test_a_model_with_no_price_is_refused() -> None:
    with pytest.raises(UnpricedModelError):
        chosen("openai", "gpt-unknown", "")
