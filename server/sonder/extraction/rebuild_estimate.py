"""What a rebuild would take, shown before it starts. No model is asked.

The figures are rough. The monthly limit is checked at each call, so it holds
whatever a rebuild turns out to cost.
"""

from dataclasses import dataclass

from sonder.accounts.service import AccountId
from sonder.ai_gateway.service import AccountModels, RunsOn, prices_of
from sonder.database.service import Database
from sonder.extraction.rebuild_schemas import CloudOption, LocalOption, RebuildOptions
from sonder.extraction.sendable import sendable
from sonder.notes.service import (
    NoteReferences,
    Notes,
    PrivacyLevel,
    every_note_id,
)

# A note is read, its names matched and it is compared with a few others.
_CALLS = 4
# What the instructions and the other side of a comparison add to a call.
_EXTRA_TOKENS = 1_000
_ANSWER_TOKENS = 400
# About four bytes make a token in English text.
_BYTES_A_TOKEN = 4
# A guess for a recent computer with no graphics card to help.
_LOCAL_SECONDS = 25


@dataclass(frozen=True)
class _Sizes:
    """The bytes of each note AI may read, split by who may read it."""

    cloud: tuple[int, ...]
    private: tuple[int, ...]


class RebuildEstimates:
    def __init__(self, database: Database, models: AccountModels) -> None:
        self._database = database
        self._models = models
        self._notes = Notes(database)
        self._references = NoteReferences(database)

    async def options(self, owner: AccountId) -> RebuildOptions:
        sizes = await self._sizes(owner)
        every = len(sizes.cloud) + len(sizes.private)
        model = await self._models.local.model_name(owner)
        return RebuildOptions(
            local=LocalOption(model=model, notes=every, minutes=_minutes(every)),
            cloud=await self._cloud(owner, sizes),
        )

    async def _cloud(self, owner: AccountId, sizes: _Sizes) -> CloudOption | None:
        # A server you chose outside your network has no price to show.
        if await self._models.cloud.runs_on(owner) is not RunsOn.CLOUD:
            return None
        if await self._models.cloud.cloud_model(owner) is None:
            return None
        chosen = await self._models.cloud.current(owner)
        spent = await self._models.cloud.spending(owner)
        price = prices_of(chosen.model)
        if price is None:
            return None
        cost = sum(
            price.cost(
                _CALLS * (size // _BYTES_A_TOKEN + _EXTRA_TOKENS),
                _CALLS * _ANSWER_TOKENS,
            )
            for size in sizes.cloud
        )
        return CloudOption(
            company=chosen.company,
            model=chosen.model,
            cloud_notes=len(sizes.cloud),
            private_notes=len(sizes.private),
            cost_microdollars=cost,
            left_microdollars=max(0, spent.cap_microdollars - spent.spent_microdollars),
            cap_microdollars=spent.cap_microdollars,
        )

    async def _sizes(self, owner: AccountId) -> _Sizes:
        async with self._database.transaction() as session:
            note_ids = await every_note_id(session, owner)
        cloud: list[int] = []
        private: list[int] = []
        for note_id in note_ids:
            note = await self._notes.latest(owner, note_id)
            readable = await sendable(self._references, owner, note_id, note.paragraphs)
            if not readable:
                continue
            levels = await self._references.paragraph_privacy(
                owner, [(note_id, p.id) for p in readable]
            )
            size = sum(len(p.text.encode()) for p in readable)
            open_to_cloud = all(
                x is PrivacyLevel.CLOUD_ALLOWED for x in levels.values()
            )
            (cloud if open_to_cloud else private).append(size)
        return _Sizes(tuple(cloud), tuple(private))


def _minutes(notes: int) -> int:
    return -(-notes * _LOCAL_SECONDS // 60)
