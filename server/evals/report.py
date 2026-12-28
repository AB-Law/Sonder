"""Writes a score as a test report, with the targets it has to meet."""

from evals.scoring import Count, Score

LEAST_RIGHT = 0.8
LEAST_LINKS_FOUND = 0.6


def right_share(score: Score) -> float:
    """Of everything suggested, how much was right."""
    total = score.items + score.links + score.related
    suggested = total.found + total.wrong
    return total.found / suggested if suggested else 0.0


def links_share(score: Score) -> float:
    """Of the real links, how many were found."""
    real = score.links.found + score.links.missed
    return score.links.found / real if real else 0.0


def targets(score: Score) -> tuple[tuple[str, bool], ...]:
    return (
        (f"No wrong merges: {score.wrong_merges}", score.wrong_merges == 0),
        (
            f"At least 80% of suggestions right: {right_share(score):.0%}",
            right_share(score) >= LEAST_RIGHT,
        ),
        (
            f"At least 60% of real links found: {links_share(score):.0%}",
            links_share(score) >= LEAST_LINKS_FOUND,
        ),
    )


def passed(score: Score) -> bool:
    return all(met for _, met in targets(score))


def report(score: Score) -> str:
    return "\n".join(
        [
            f"{'':<20}{'found':>7}{'missed':>8}{'wrong':>7}",
            _row("People and things", score.items),
            _row("Links", score.links),
            _row("Related notes", score.related),
            f"Links with the right kind: {score.right_kind} of {score.links.found}",
            "",
            *(f"{'PASS' if met else 'FAIL'}  {line}" for line, met in targets(score)),
        ]
    )


def _row(name: str, count: Count) -> str:
    return f"{name:<20}{count.found:>7}{count.missed:>8}{count.wrong:>7}"
