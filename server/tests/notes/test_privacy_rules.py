"""Who may read a note, before any database is involved."""

import pytest

from sonder.notes.privacy_rules import note_level, strictest
from sonder.notes.privacy_schemas import PrivacyLevel, PrivacySetting

CLOUD = PrivacyLevel.CLOUD_ALLOWED
LOCAL = PrivacyLevel.LOCAL_ONLY
NO_AI = PrivacyLevel.NO_AI


@pytest.mark.parametrize(
    ("setting", "ordinary", "journal_or_inbox"),
    [
        (PrivacySetting.DEFAULT, CLOUD, LOCAL),
        (PrivacySetting.LOCAL_ONLY, LOCAL, LOCAL),
        (PrivacySetting.CLOUD_ALLOWED, CLOUD, CLOUD),
        (PrivacySetting.NO_AI, NO_AI, NO_AI),
    ],
)
def test_each_setting(
    setting: PrivacySetting, ordinary: PrivacyLevel, journal_or_inbox: PrivacyLevel
) -> None:
    assert note_level(setting, journal_or_inbox=False) == ordinary
    assert note_level(setting, journal_or_inbox=True) == journal_or_inbox


def test_the_strictest_level_wins() -> None:
    assert strictest([CLOUD, LOCAL]) == LOCAL
    assert strictest([NO_AI, LOCAL, CLOUD]) == NO_AI
    assert strictest([]) == CLOUD
