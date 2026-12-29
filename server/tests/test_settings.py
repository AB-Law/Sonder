"""The settings that are worked out from other settings."""

import pytest

from sonder.settings import Settings


def test_the_database_is_looked_for_on_the_port_you_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("SONDER_DATABASE_URL", raising=False)
    monkeypatch.setenv("SONDER_DB_PORT", "1234")

    assert str(Settings().database_url) == (
        "postgresql://sonder:sonder@localhost:1234/sonder"
    )


def test_a_whole_database_address_wins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SONDER_DATABASE_URL", "postgresql://u:p@localhost:5/other")
    monkeypatch.setenv("SONDER_DB_PORT", "1234")

    assert str(Settings().database_url) == "postgresql://u:p@localhost:5/other"
