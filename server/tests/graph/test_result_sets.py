"""A new set of AI results filled beside the current one."""

from uuid import UUID, uuid4

import pytest

from sonder.graph.result_set_service import (
    NoSuchResultSetError,
    ResultSets,
    working_in,
)
from sonder.graph.review_service import ReviewQueue
from sonder.graph.service import (
    EntityNotFoundError,
    FoundList,
    FoundLists,
    KnownItems,
    Merging,
    NewLink,
    NewMention,
    NewSuggestion,
    NoteFindings,
    Origin,
    Questions,
    linked_outside,
    read_graph_archive,
)
from sonder.library.service import NoteDeletion
from sonder.notes.service import MAIN_WORLD_ID, move_to_world
from tests.accounts_in_database import OTHER, OWNER
from tests.graph.test_findings import (
    Run,
    Stored,
    World,
    linked,
    person,
    run,
    settings,
)

__all__ = ["run", "settings"]

pytestmark = pytest.mark.integration


async def read(
    world: World, note: Stored, name: str, *targets: Stored, ask: Stored | None = None
) -> None:
    """AI found this person in the note, and a link to each target."""
    asked = () if ask is None else (_is_note(note, name, ask),)
    await world.findings.store(
        OWNER,
        NoteFindings(
            note_id=note.note_id,
            mentions=(person(note, name, name),),
            links=tuple(linked(note, target) for target in targets),
            suggestions=asked,
        ),
    )


def _is_note(note: Stored, name: str, target: Stored) -> NewSuggestion:
    mention: NewMention = person(note, name, name)
    return NewSuggestion(
        kind=mention.kind,
        name=name,
        passage_id=note.paragraph_id,
        quote=name,
        target_note_id=target.note_id,
    )


async def shown(world: World, note: Stored) -> FoundList:
    return await FoundLists(world.database).of_note(OWNER, note.note_id)


async def seen(world: World, note: Stored) -> tuple[list[str], list[UUID]]:
    """The names found in the note, and where its links go."""
    found = await shown(world, note)
    links = await world.links.outgoing(OWNER, note.note_id)
    return [x.name for x in found.items], [x.link.to_note_id for x in links]


def test_the_app_shows_only_the_current_set(run: Run) -> None:
    async def scenario(world: World) -> None:
        note = await world.note()
        old, new, ask = [await world.note(x) for x in ("Old", "New", "Asked")]
        await read(world, note, "Priya", old)
        sets = ResultSets(world.database)
        new_set = await sets.start(OWNER)
        with working_in(new_set):
            await read(world, note, "Arun", new, ask=ask)
            # Its name is in the question, so it is not listed on its own.
            assert await seen(world, note) == ([], [new.note_id])
            assert [x.name for x in (await shown(world, note)).questions] == ["Arun"]
            assert await world.names() == ["Arun"]

        assert await seen(world, note) == (["Priya"], [old.note_id])
        assert await world.names() == ["Priya"]
        assert await Questions(world.database).open(OWNER) == ()
        queue = ReviewQueue(world.database)
        assert await queue.waiting(OWNER) == ()
        assert [x.name for x in await queue.mergeable(OWNER)] == ["Priya"]
        known = KnownItems(world.database)
        (item,) = await known.in_world(OWNER, MAIN_WORLD_ID, uuid4())
        assert item.name == "Priya"
        assert await world.links.backlinks(OWNER, new.note_id) == ()
        async with world.database.transaction() as session:
            graph = await read_graph_archive(session, OWNER)
            held = await linked_outside(session, OWNER, frozenset({new.note_id}))
        assert [x.to_note_id for x in graph.links] == [old.note_id]
        assert len(graph.entities) == len(graph.mentions) == 1
        assert graph.suggestions == ()
        assert held == frozenset()

    run(scenario)


def test_a_new_set_can_be_thrown_away(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, target = await world.note(), await world.note("Ambition")
        await read(world, note, "Priya", target)
        sets = ResultSets(world.database)
        new_set = await sets.start(OWNER)
        assert await sets.start(OWNER) == new_set
        assert await sets.new_set(OWNER) == new_set
        with working_in(new_set):
            await read(world, note, "Arun", target)

        await sets.discard(OWNER, new_set)

        assert await sets.new_set(OWNER) is None
        assert await seen(world, note) == (["Priya"], [target.note_id])
        with working_in(new_set):
            assert await world.names() == []

    run(scenario)


def test_a_new_set_can_replace_the_current_one(run: Run) -> None:
    async def scenario(world: World) -> None:
        note = await world.note()
        old, new, yours = [await world.note(x) for x in ("Old", "New", "Yours")]
        await read(world, note, "Priya", old, ask=old)
        sets = ResultSets(world.database)
        new_set = await sets.start(OWNER)
        with working_in(new_set):
            await read(world, note, "Arun", new, yours)
        # Made while the new set waited, so AI must not repeat it.
        await world.links.create(
            OWNER,
            NewLink(
                link_id=uuid4(), from_note_id=note.note_id, to_note_id=yours.note_id
            ),
        )

        await sets.make_current(OWNER, new_set)

        assert await sets.new_set(OWNER) is None
        assert await world.names() == ["Arun"]
        assert await Questions(world.database).open(OWNER) == ()
        links = await world.links.outgoing(OWNER, note.note_id)
        assert {(x.link.to_note_id, x.link.origin) for x in links} == {
            (new.note_id, Origin.AI),
            (yours.note_id, Origin.YOU),
        }
        with pytest.raises(NoSuchResultSetError):
            await sets.make_current(OWNER, new_set)

    run(scenario)


def test_a_new_set_does_not_repeat_your_link(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, target = await world.note(), await world.note("Ambition")
        link = NewLink(
            link_id=uuid4(), from_note_id=note.note_id, to_note_id=target.note_id
        )
        await world.links.create(OWNER, link)
        new_set = await ResultSets(world.database).start(OWNER)
        with working_in(new_set):
            await read(world, note, "Arun", target)
            (only,) = await world.links.outgoing(OWNER, note.note_id)
            assert only.link.origin == Origin.YOU

    run(scenario)


def test_deleting_a_note_reaches_both_sets(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, target = await world.note(), await world.note("Ambition")
        await read(world, note, "Priya", target, ask=target)
        new_set = await ResultSets(world.database).start(OWNER)
        with working_in(new_set):
            await read(world, note, "Arun", target, ask=target)

        await NoteDeletion(world.database).delete(OWNER, note.note_id)

        with working_in(new_set):
            assert await world.names() == []
            assert await world.links.backlinks(OWNER, target.note_id) == ()

    run(scenario)


def test_a_new_set_does_not_hold_a_note_in_its_world(run: Run) -> None:
    async def scenario(world: World) -> None:
        note, target = await world.note(), await world.note("Ambition")
        sets = ResultSets(world.database)
        new_set = await sets.start(OWNER)
        with working_in(new_set):
            await read(world, note, "Arun", target)

        other_world = uuid4()
        async with world.database.transaction() as session:
            await move_to_world(session, OWNER, [target.note_id], other_world)
        await sets.make_current(OWNER, new_set)

        assert await world.links.outgoing(OWNER, note.note_id) == ()
        assert await world.names() == ["Arun"]

    run(scenario)


def test_a_new_set_is_only_its_owners(run: Run) -> None:
    async def scenario(world: World) -> None:
        note = await world.note()
        sets = ResultSets(world.database)
        new_set = await sets.start(OWNER)
        with working_in(new_set):
            await read(world, note, "Arun")

        assert await sets.new_set(OTHER) is None
        await sets.discard(OTHER, new_set)
        with pytest.raises(NoSuchResultSetError):
            await sets.make_current(OTHER, new_set)

        assert await sets.new_set(OWNER) == new_set
        with working_in(new_set):
            assert await world.names() == ["Arun"]

    run(scenario)


def test_merges_stay_inside_their_set(run: Run) -> None:
    async def scenario(world: World) -> None:
        first, second = await world.note(), await world.note()
        await read(world, first, "Priya")
        new_set = await ResultSets(world.database).start(OWNER)
        with working_in(new_set):
            await read(world, second, "Arun")
            (arun,) = (await shown(world, second)).items
        (priya,) = (await shown(world, first)).items

        with pytest.raises(EntityNotFoundError):
            await Merging(world.database).merge(OWNER, priya.entity_id, arun.entity_id)

        assert await world.names() == ["Priya"]

    run(scenario)
