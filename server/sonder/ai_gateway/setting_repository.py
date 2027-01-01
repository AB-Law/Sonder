"""Writes and reads `ai_setting` and `ai_key`, always for one owner."""

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from sonder.accounts.service import AccountId
from sonder.ai_gateway.cloud_models import DEFAULT_COMPANY
from sonder.ai_gateway.runs_on import RunsOn
from sonder.ai_gateway.schemas import Company, ModelChoice, SavedKey
from sonder.ai_gateway.setting_tables import (
    DEFAULT_CAP_MICRODOLLARS,
    AiKeyRow,
    AiSettingRow,
)


async def choice(session: AsyncSession, owner: AccountId) -> ModelChoice:
    row = await session.get(AiSettingRow, owner)
    if row is None:
        return ModelChoice(company=DEFAULT_COMPANY)
    return ModelChoice(company=Company(row.company), model=row.model)


async def runs_on(session: AsyncSession, owner: AccountId) -> RunsOn:
    row = await session.get(AiSettingRow, owner)
    return RunsOn.COMPUTER if row is None else RunsOn(row.runs_on)


async def set_runs_on(session: AsyncSession, owner: AccountId, where: RunsOn) -> None:
    row = await _row(session, owner)
    row.runs_on = where.value


async def search_model(session: AsyncSession, owner: AccountId) -> str:
    row = await session.get(AiSettingRow, owner)
    return "" if row is None else row.search_model


async def set_search_model(session: AsyncSession, owner: AccountId, model: str) -> None:
    row = await _row(session, owner)
    row.search_model = model


async def monthly_cap(session: AsyncSession, owner: AccountId) -> int:
    row = await session.get(AiSettingRow, owner)
    return DEFAULT_CAP_MICRODOLLARS if row is None else row.monthly_cap_microdollars


async def choose(session: AsyncSession, owner: AccountId, new: ModelChoice) -> None:
    row = await session.get(AiSettingRow, owner)
    if row is None:
        session.add(AiSettingRow(owner_id=owner, **new.model_dump(mode="json")))
    else:
        row.company, row.model = new.company.value, new.model


async def choose_if_first(
    session: AsyncSession, owner: AccountId, company: Company
) -> None:
    """With no other key saved, the company of this one is the one used."""
    others = {key.company for key in await saved_keys(session, owner)} - {company}
    if not others and (await choice(session, owner)).company is not company:
        await choose(session, owner, ModelChoice(company=company))


async def set_cap(session: AsyncSession, owner: AccountId, cap: int) -> None:
    row = await _row(session, owner)
    row.monthly_cap_microdollars = cap


async def local_model(session: AsyncSession, owner: AccountId) -> str:
    """Empty if none was chosen."""
    row = await session.get(AiSettingRow, owner)
    return "" if row is None else row.local_model


async def _row(session: AsyncSession, owner: AccountId) -> AiSettingRow:
    """The account's settings, made with the defaults if it has none."""
    row = await session.get(AiSettingRow, owner)
    if row is None:
        row = AiSettingRow(owner_id=owner, company=DEFAULT_COMPANY.value)
        session.add(row)
    return row


async def save_key(
    session: AsyncSession, owner: AccountId, key: SavedKey, locked: bytes
) -> None:
    await remove_key(session, owner, key.company)
    session.add(
        AiKeyRow(
            owner_id=owner,
            company=key.company.value,
            last_four=key.last_four,
            locked_key=locked,
        )
    )


async def remove_key(session: AsyncSession, owner: AccountId, company: Company) -> None:
    await session.execute(
        delete(AiKeyRow).where(
            AiKeyRow.owner_id == owner, AiKeyRow.company == company.value
        )
    )


async def saved_keys(session: AsyncSession, owner: AccountId) -> tuple[SavedKey, ...]:
    rows = await session.scalars(
        select(AiKeyRow).where(AiKeyRow.owner_id == owner).order_by(AiKeyRow.company)
    )
    return tuple(
        SavedKey(company=Company(row.company), last_four=row.last_four) for row in rows
    )


async def locked_key(
    session: AsyncSession, owner: AccountId, company: Company
) -> bytes | None:
    row = await session.get(AiKeyRow, (owner, company.value))
    return None if row is None else row.locked_key
