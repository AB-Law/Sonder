"""The cloud companies and their models. No database and no AI calls.

Names were checked on 2026-12-28; see cloud-models.md.
"""

import re

from sonder.ai_gateway.prices import PRICES
from sonder.ai_gateway.schemas import Company, ModelChoice, UnknownModelError

DEFAULT_COMPANY = Company.ANTHROPIC
DEFAULT_CLOUD_MODELS = {
    Company.ANTHROPIC: "claude-haiku-5-5",
    Company.OPENAI: "gpt-6-luna",
}

# A model name starts like this. It also keeps a key that was pasted into the
# wrong box from being stored as a model name, where it could be read back.
_MODEL_NAMES = {
    Company.ANTHROPIC: re.compile(r"claude-[a-z0-9.-]{1,60}"),
    Company.OPENAI: re.compile(r"(gpt-|o[0-9])[a-z0-9.-]{0,60}"),
}


def check_cloud_model(company: Company, model: str) -> str:
    """The name, if it can be this company's. Empty means the default one."""
    if model and not _MODEL_NAMES[company].fullmatch(model):
        raise UnknownModelError
    return model


# Every model that has a price, under its company. These are the ones offered.
CHOICES = tuple(
    ModelChoice(company=company, model=model)
    for company, names in _MODEL_NAMES.items()
    for model in PRICES
    if names.fullmatch(model)
)
