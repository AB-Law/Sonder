"""Endpoints for the cloud model, its keys and the limit. A key only goes in."""

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from sonder.ai_gateway.service import (
    AiSettings,
    BadAddressError,
    CloudSettings,
    Company,
    FixedServerError,
    GatewayError,
    KeyCheckResult,
    ModelChoice,
    NoKeyError,
    RunsOnChoice,
    SavedKey,
    SearchModelChoice,
    Spending,
    UnknownModelError,
    UnpricedModelError,
)
from sonder.api.session import Owner

SHORTEST_KEY = 20
LONGEST_KEY = 500
# 1,000 US dollars, so that a slip of the finger cannot lift the limit away.
HIGHEST_CAP = 1_000_000_000


class NewKey(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: SecretStr

    @field_validator("key")
    @classmethod
    def looks_like_a_key(cls, key: SecretStr) -> SecretStr:
        """The message never quotes the key."""
        text = key.get_secret_value().strip()
        plain = text.isascii() and text.isprintable() and " " not in text
        if not plain or not SHORTEST_KEY <= len(text) <= LONGEST_KEY:
            raise ValueError("This does not look like an API key.")
        return SecretStr(text)


class KeyCheck(BaseModel):
    result: KeyCheckResult


class NewCap(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cap_microdollars: int = Field(ge=0, le=HIGHEST_CAP)


async def ai_refused(_request: Request, error: Exception) -> JSONResponse:
    if not isinstance(error, GatewayError):
        raise error
    codes: dict[type[GatewayError], int] = {
        NoKeyError: status.HTTP_404_NOT_FOUND,
        BadAddressError: status.HTTP_422_UNPROCESSABLE_CONTENT,
        FixedServerError: status.HTTP_403_FORBIDDEN,
        UnknownModelError: status.HTTP_422_UNPROCESSABLE_CONTENT,
        UnpricedModelError: status.HTTP_422_UNPROCESSABLE_CONTENT,
    }
    code = codes.get(type(error), status.HTTP_409_CONFLICT)
    return JSONResponse({"detail": str(error)}, status_code=code)


def ai_router(cloud: CloudSettings) -> APIRouter:
    router = APIRouter(prefix="/ai", tags=["ai"])

    @router.put("/spending/cap")
    async def set_cap(new: NewCap, owner: Owner) -> Spending:
        return await cloud.set_cap(owner, new.cap_microdollars)

    @router.get("/settings")
    async def current_settings(owner: Owner) -> AiSettings:
        return await cloud.current(owner)

    @router.get("/spending")
    async def spending(owner: Owner) -> Spending:
        return await cloud.spending(owner)

    @router.put("/settings")
    async def choose_model(choice: ModelChoice, owner: Owner) -> AiSettings:
        return await cloud.choose(owner, choice)

    @router.put("/settings/search-model")
    async def choose_search(choice: SearchModelChoice, owner: Owner) -> AiSettings:
        return await cloud.set_search_model(owner, choice.search_model)

    @router.put("/settings/where")
    async def choose_where(choice: RunsOnChoice, owner: Owner) -> AiSettings:
        return await cloud.set_runs_on(owner, choice.runs_on)

    _add_key_routes(router, cloud)
    return router


def _add_key_routes(router: APIRouter, cloud: CloudSettings) -> None:
    @router.put("/keys/{company}")
    async def save_key(company: Company, new: NewKey, owner: Owner) -> SavedKey:
        return await cloud.save_key(owner, company, new.key)

    @router.delete("/keys/{company}", status_code=status.HTTP_204_NO_CONTENT)
    async def remove_key(company: Company, owner: Owner) -> None:
        await cloud.remove_key(owner, company)

    @router.post("/keys/{company}/test")
    async def test_key(company: Company, owner: Owner) -> KeyCheck:
        return KeyCheck(result=await cloud.test_key(owner, company))
