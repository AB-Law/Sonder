"""Endpoints for the AI work that is waiting or has failed."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, ConfigDict

from sonder.ai_gateway.service import TaskName
from sonder.api.session import Owner
from sonder.extraction.service import Status, UnfinishedJobs
from sonder.notes.service import NoteReferences


class AiJob(BaseModel):
    note_id: UUID
    task: TaskName
    # The note's name, empty if nothing is written in it.
    note_name: str
    status: Status
    failure: str
    attempts: int


class Retry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note_id: UUID
    task: TaskName


def ai_jobs_router(jobs: UnfinishedJobs, notes: NoteReferences) -> APIRouter:
    router = APIRouter(prefix="/ai/jobs", tags=["ai"])

    @router.get("")
    async def unfinished(owner: Owner) -> list[AiJob]:
        found = await jobs.all_of(owner)
        names = await notes.names(owner, {job.note_id for job in found})
        return [
            AiJob(note_name=names.get(job.note_id, ""), **job.model_dump())
            for job in found
        ]

    @router.post("/retry", status_code=status.HTTP_204_NO_CONTENT)
    async def retry(asked: Retry, owner: Owner) -> None:
        if not await jobs.retry(owner, asked.note_id, asked.task):
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No failed job to retry.")

    return router
