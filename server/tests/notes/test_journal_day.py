"""Which day it is depends on where the writer is."""

from datetime import UTC, date, datetime

import pytest

from sonder.notes.journal_day import day_in


@pytest.mark.parametrize(
    ("time_zone", "moment", "day"),
    [
        # JOUR-1: 23:59 and then 00:01 in India.
        ("Asia/Kolkata", datetime(2026, 3, 1, 18, 29, tzinfo=UTC), date(2026, 3, 1)),
        ("Asia/Kolkata", datetime(2026, 3, 1, 18, 31, tzinfo=UTC), date(2026, 3, 2)),
        # The same moment is still the day before further west.
        ("America/New_York", datetime(2026, 3, 1, 3, 0, tzinfo=UTC), date(2026, 2, 28)),
        # Clocks went forward in London that night.
        ("Europe/London", datetime(2026, 3, 29, 23, 30, tzinfo=UTC), date(2026, 3, 30)),
    ],
)
def test_the_day_is_read_from_the_calendar_of_the_time_zone(
    time_zone: str, moment: datetime, day: date
) -> None:
    assert day_in(time_zone, moment) == day
