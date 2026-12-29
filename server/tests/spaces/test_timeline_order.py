"""The order of a timeline, without a database."""

from datetime import UTC, datetime
from uuid import NAMESPACE_OID, UUID, uuid5

import pytest
from pydantic import ValidationError

from sonder.spaces.timeline_order import in_order, makes_circle
from sonder.spaces.timeline_schemas import EventDetails, Placement, Side, StoredEvent


def key(name: str) -> UUID:
    return uuid5(NAMESPACE_OID, name)


def dated(name: str, date: str) -> StoredEvent:
    return StoredEvent(id=key(name), name=name, date=date, created_at=datetime.now(UTC))


def placed(name: str, side: Side, anchor: str, words: str | None = None) -> StoredEvent:
    place = Placement(side=side, anchor_id=key(anchor), words=words)
    return StoredEvent(
        id=key(name), name=name, placement=place, created_at=datetime.now(UTC)
    )


def names(*events: StoredEvent) -> list[str]:
    return [event.name for event in in_order(events)]


def test_stor_7_a_told_time_sits_after_the_coup_with_no_date() -> None:
    march = placed("march", Side.AFTER, "coup", "the winter after the coup")
    treaty, coup = dated("treaty", "1920"), dated("coup", "1912-10-14")

    assert names(treaty, march, coup) == ["coup", "march", "treaty"]
    assert march.date is None


def test_dates_of_any_precision_go_earliest_first() -> None:
    events = [
        dated(date, date) for date in ("1913", "1912-10-14", "1912", "1912-10", "0999")
    ]

    assert names(*events) == ["0999", "1912", "1912-10", "1912-10-14", "1913"]


def test_placed_events_move_with_their_anchor() -> None:
    gate = placed("gate", Side.AFTER, "march")
    march = placed("march", Side.AFTER, "coup")
    trial = placed("trial", Side.AFTER, "coup")
    plot = placed("plot", Side.BEFORE, "coup")
    rumour = placed("rumour", Side.BEFORE, "plot")
    early = dated("riots", "1911")

    assert names(dated("coup", "1912"), gate, march, trial, plot, rumour, early) == [
        "riots",
        "rumour",
        "plot",
        "coup",
        "trial",
        "march",
        "gate",
    ]
    assert names(dated("coup", "1910"), march, gate, early) == [
        "coup",
        "march",
        "gate",
        "riots",
    ]


def test_of_two_on_the_same_side_the_newest_sits_closest() -> None:
    events = [
        dated("coup", "1912"),
        placed("old before", Side.BEFORE, "coup"),
        placed("old after", Side.AFTER, "coup"),
        placed("new before", Side.BEFORE, "coup"),
        placed("new after", Side.AFTER, "coup"),
        dated("same year", "1912"),
    ]

    assert names(*events) == [
        "old before",
        "new before",
        "coup",
        "new after",
        "old after",
        "same year",
    ]


def test_a_very_long_chain_is_ordered() -> None:
    chain = [placed(str(n), Side.AFTER, str(n - 1)) for n in range(1, 3000)]

    assert names(dated("0", "0001"), *chain) == [str(n) for n in range(3000)]


def test_stor_7_a_circle_is_found() -> None:
    events = [
        dated("coup", "1912"),
        placed("march", Side.AFTER, "coup"),
        placed("gate", Side.AFTER, "march"),
    ]

    assert makes_circle(events, key("coup"), key("gate"))
    assert makes_circle(events, key("march"), key("march"))
    assert not makes_circle(events, key("gate"), key("coup"))


@pytest.mark.parametrize("date", ["1912-02-30", "1912-13", "0000", "12", "October"])
def test_a_date_must_be_real(date: str) -> None:
    with pytest.raises(ValidationError):
        EventDetails(name="Coup", date=date)


def test_an_event_has_a_date_or_a_place_but_not_both() -> None:
    place = Placement(side=Side.AFTER, anchor_id=key("coup"))

    with pytest.raises(ValidationError):
        EventDetails(name="March")
    with pytest.raises(ValidationError):
        EventDetails(name="March", date="1912", placement=place)
