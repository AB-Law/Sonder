"""Replies to input that does not fit."""

from fastapi import Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def invalid_request(_request: Request, error: Exception) -> JSONResponse:
    """FastAPI's usual reply, without repeating what was sent.

    It could be a password or private writing.
    """
    if not isinstance(error, RequestValidationError):
        raise error
    problems = [
        {"loc": problem["loc"], "msg": problem["msg"], "type": problem["type"]}
        for problem in error.errors()
    ]
    return JSONResponse(
        {"detail": jsonable_encoder(problems)},
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
    )
