"""Endpoints for answering "Is this your note?", and taking the answer back.

The questions are read with what AI found, in found.py.
"""

from collections.abc import Awaitable, Callable
from uuid import UUID

from fastapi import APIRouter, status

from sonder.accounts.service import AccountId
from sonder.api.session import Owner
from sonder.graph.service import Answers


def questions_router(answers: Answers) -> APIRouter:
    router = APIRouter(prefix="/found/questions/{suggestion_id}", tags=["found"])
    for path, act in (
        ("/approve", answers.approve),
        ("/reject", answers.reject),
        ("/take-back", answers.take_back),
    ):
        _add(router, path, act)
    return router


def _add(
    router: APIRouter, path: str, act: Callable[[AccountId, UUID], Awaitable[None]]
) -> None:
    async def answer(suggestion_id: UUID, owner: Owner) -> None:
        await act(owner, suggestion_id)

    router.add_api_route(
        path,
        answer,
        methods=["POST"],
        status_code=status.HTTP_204_NO_CONTENT,
        responses={status.HTTP_404_NOT_FOUND: {}},
        name=f"{act.__name__}_question",
    )
