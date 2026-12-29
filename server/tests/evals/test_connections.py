"""The scoring of connections (SELF-1, SELF-5), on fixed answers."""

from evals.connections import Asked, passed


def _asked(*reasons: str) -> list[Asked]:
    return [Asked(("journal-01", "idea-01"), reason) for reason in reasons]


def test_it_passes_when_half_are_connected_by_what_they_share() -> None:
    assert passed(_asked("Both are about the move.", ""))


def test_it_fails_when_too_few_are_connected() -> None:
    assert not passed(_asked("Both are about the move.", "", ""))


def test_it_fails_on_a_word_about_the_writer() -> None:
    assert not passed(_asked("Both show that you are anxious about the move."))
