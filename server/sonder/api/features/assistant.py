"""The assistant: asking a question, and which model would answer. Reading only."""

from fastapi import APIRouter, FastAPI, Request, status
from fastapi.responses import JSONResponse

from sonder.ai_gateway.service import AccountModels
from sonder.api.session import Owner
from sonder.assistant.answer_schemas import Asked, AskRefusedError, Refusal, Reply
from sonder.assistant.answer_service import Assistant
from sonder.assistant.answering_models_service import (
    AnsweringModels,
    answering_models,
)
from sonder.database.service import Database
from sonder.settings import Settings
from sonder.spaces.about_service import models_knowing_spaces


def add_routes_with_settings(
    app: FastAPI, database: Database, settings: Settings
) -> None:
    models = models_knowing_spaces(database, settings)
    app.include_router(_router(Assistant(database, models), models))
    app.add_exception_handler(AskRefusedError, _refused)


async def _refused(_request: Request, error: Exception) -> JSONResponse:
    if not isinstance(error, AskRefusedError):
        raise error
    refusal = Refusal(detail=str(error), reason=error.reason)
    return JSONResponse(refusal.model_dump(mode="json"), status.HTTP_409_CONFLICT)


def _router(assistant: Assistant, models: AccountModels) -> APIRouter:
    router = APIRouter(prefix="/assistant", tags=["assistant"])

    # POST, so that the question is not written into access logs.
    @router.post("/ask", responses={status.HTTP_409_CONFLICT: {"model": Refusal}})
    async def ask(asked: Asked, owner: Owner) -> Reply:
        return await assistant.ask(owner, asked)

    @router.get("/models")
    async def who_answers(owner: Owner) -> AnsweringModels:
        return await answering_models(models, owner)

    return router
