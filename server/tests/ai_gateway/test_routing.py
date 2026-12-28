"""Where a request may go. No database."""

import pytest
from pydantic import ValidationError

from sonder.ai_gateway.routing import place_for
from sonder.ai_gateway.service import (
    AiRequest,
    ModelUnavailableError,
    NoAiError,
    Place,
)
from sonder.notes.service import PrivacyLevel

CLOUD = PrivacyLevel.CLOUD_ALLOWED
LOCAL = PrivacyLevel.LOCAL_ONLY
NO_AI = PrivacyLevel.NO_AI
BOTH = (Place.LOCAL, Place.CLOUD)


def test_public_text_goes_to_the_cloud() -> None:
    assert place_for([CLOUD, CLOUD], BOTH) == Place.CLOUD


def test_one_private_paragraph_keeps_the_whole_request_local() -> None:
    assert place_for([CLOUD, LOCAL, CLOUD], BOTH) == Place.LOCAL


def test_private_text_waits_rather_than_going_to_the_cloud() -> None:
    with pytest.raises(ModelUnavailableError):
        place_for([LOCAL], [Place.CLOUD])


def test_public_text_may_use_the_local_model() -> None:
    assert place_for([CLOUD], [Place.LOCAL]) == Place.LOCAL


@pytest.mark.parametrize("levels", [[NO_AI], [CLOUD, NO_AI], [NO_AI, LOCAL]])
def test_no_ai_text_goes_nowhere(levels: list[PrivacyLevel]) -> None:
    with pytest.raises(NoAiError):
        place_for(levels, BOTH)


@pytest.mark.parametrize(
    "task", ["", "Find people", "today I cried all evening", "a" * 51]
)
def test_note_text_cannot_be_passed_as_a_task_name(task: str) -> None:
    with pytest.raises(ValidationError):
        AiRequest.model_validate({"task": task, "passages": []})


def test_a_request_takes_no_loose_text() -> None:
    with pytest.raises(ValidationError):
        AiRequest.model_validate(
            {"task": "find_people", "passages": [], "text": "from a note"}
        )
