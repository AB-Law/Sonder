"""The note tables, on a real database that was empty before the migrations."""

import asyncio
from collections.abc import Awaitable, Callable
from uuid import UUID, uuid4

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.sql.schema import SchemaItem

from sonder.ai_gateway import tables as ai_tables
from sonder.database.service import Base, Database, sqlalchemy_url
from sonder.extraction import tables as job_tables
from sonder.graph import tables as graph_tables
from sonder.library import tables as library_tables
from sonder.notes.tables import MAIN_WORLD_ID, ObjectRow, ObjectVersionRow, PassageRow
from sonder.settings import Settings
from tests.accounts_in_database import OWNER, add_account

pytestmark = pytest.mark.integration


def with_database(
    settings: Settings, work: Callable[[Database], Awaitable[None]]
) -> None:
    async def run() -> None:
        database = Database(settings.database_url)
        try:
            await work(database)
        finally:
            await database.close()

    add_account(settings)
    asyncio.run(run())


def version(object_id: UUID, number: int, based_on: UUID | None) -> ObjectVersionRow:
    return ObjectVersionRow(
        id=uuid4(),
        object_id=object_id,
        number=number,
        based_on_id=based_on,
        content={"type": "doc", "text": "नमस्ते வணக்கம் 🌱"},
    )


async def add_note(database: Database) -> ObjectVersionRow:
    note = ObjectRow(id=uuid4(), owner_id=OWNER)
    first = version(note.id, 1, None)
    async with database.transaction() as session:
        session.add(note)
        await session.flush()
        session.add(first)
    return first


def test_a_note_keeps_every_version_and_is_in_the_main_world(
    migrated_database: Settings,
) -> None:
    async def work(database: Database) -> None:
        first = await add_note(database)
        async with database.transaction() as session:
            session.add(version(first.object_id, 2, first.id))

        async with database.transaction() as session:
            note = await session.get_one(ObjectRow, first.object_id)
            saved = await session.scalars(
                select(ObjectVersionRow)
                .where(ObjectVersionRow.object_id == first.object_id)
                .order_by(ObjectVersionRow.number)
            )
            assert note.world_id == MAIN_WORLD_ID
            assert [row.content for row in saved] == [first.content, first.content]

    with_database(migrated_database, work)


def test_the_same_paragraph_id_can_be_in_two_notes(
    migrated_database: Settings,
) -> None:
    paragraph = uuid4()

    async def work(database: Database) -> None:
        for _ in range(2):
            first = await add_note(database)
            async with database.transaction() as session:
                session.add(
                    PassageRow(
                        object_id=first.object_id,
                        id=paragraph,
                        position=0,
                        text="Copied words",
                        changed_in_id=first.id,
                    )
                )

    with_database(migrated_database, work)


def test_a_version_cannot_be_based_on_another_notes_version(
    migrated_database: Settings,
) -> None:
    async def work(database: Database) -> None:
        mine = await add_note(database)
        other = await add_note(database)
        with pytest.raises(IntegrityError):
            async with database.transaction() as session:
                session.add(version(mine.object_id, 2, other.id))

    with_database(migrated_database, work)


def test_an_error_saves_nothing(migrated_database: Settings) -> None:
    note_id = uuid4()

    async def fail_after_saving(database: Database) -> None:
        async with database.transaction() as session:
            session.add(ObjectRow(id=note_id, owner_id=OWNER))
            await session.flush()
            raise RuntimeError("stop")

    async def work(database: Database) -> None:
        with pytest.raises(RuntimeError):
            await fail_after_saving(database)
        async with database.transaction() as session:
            assert await session.get(ObjectRow, note_id) is None

    with_database(migrated_database, work)


def is_ours(
    item: SchemaItem, name: str | None, kind: str, reflected: bool, other: object
) -> bool:
    """Skip the job queue's tables, which have no classes here."""
    return not (kind == "table" and reflected and other is None)


def test_the_migrations_build_what_the_classes_describe(
    migrated_database: Settings,
) -> None:
    # Every table class has to be loaded, or its table looks like an extra one.
    assert graph_tables.LinkRow.__tablename__ in Base.metadata.tables
    assert library_tables.ImageRow.__tablename__ in Base.metadata.tables
    assert ai_tables.AiCallRow.__tablename__ in Base.metadata.tables
    assert job_tables.AiJobRow.__tablename__ in Base.metadata.tables
    engine = create_engine(sqlalchemy_url(migrated_database.database_url))
    with engine.connect() as connection:
        context = MigrationContext.configure(
            connection, opts={"include_object": is_ours}
        )
        differences = compare_metadata(context, Base.metadata)
    engine.dispose()

    assert differences == []
