"""Which calendar day it is for the writer."""

from datetime import date, datetime
from zoneinfo import ZoneInfo


def day_in(time_zone: str, moment: datetime) -> date:
    """The date on the calendar in that time zone at that moment."""
    return moment.astimezone(ZoneInfo(time_zone)).date()
