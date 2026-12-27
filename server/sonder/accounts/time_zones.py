"""Which time zone names are accepted."""

from functools import cache
from zoneinfo import available_timezones

# A file some systems have. It means "wherever the server is", not a place.
_NOT_A_ZONE = "localtime"


@cache
def known_time_zones() -> frozenset[str]:
    """Every IANA name, including old ones such as Asia/Calcutta.

    Browsers still send some of the old names, and not every system keeps them,
    so the tzdata package is installed to fill the gaps.
    """
    return frozenset(available_timezones()) - {_NOT_A_ZONE}
