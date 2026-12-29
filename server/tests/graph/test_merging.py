"""Merging and splitting found items, and the questions about doubtful matches."""

from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from sonder.graph.service import (
    Answers,
    CannotMergeError,
    CannotSplitError,
    EntityNotFoundError,
    FoundAcrossWorldsError,
    FoundKind,
    FoundLists,
    KnownItems,
    Merging,
    NewAiLink,
    NewMention,
    NewSuggestion,
    NoteFindings,
    PuttingBack,
    Question,
    Questions,
    RemovedItem,
    RemovedPlace,
    SuggestionNotFoundError,
    read_graph_archive,
)
from sonder.library.service import NoteDeletion
from sonder.notes.service import MAIN_WORLD_ID, move_to_world
from tests.accounts_in_database import OTHER, OWNER
from tests.graph.test_findings import Run, Stored, World, run, settings

__all__ = ["run", "settings"]

pytestmark = pytest.mark.integration


async def found_in(
    world: World,
    words: str,
    name: str,
    *asks: NewSuggestion,
    entity_id: UUID | None = None,
) -> Stored:
    """A new note in which AI found a person by this name."""
    note = await world.note(words)
    await store(world, note, name, *asks, entity_id=entity_id)
    return note


async def store(
    world: World,
    note: Stored,
    name: str,
    *asks: NewSuggestion,
    entity_id: UUID | None = None,
) -> None:
    mention = NewMention(
        kind=FoundKind.PERSON,
        name=name,
        passage_id=note.paragraph_id,
        quote=name,
        entity_id=entity_id,
    )
    suggestions = tuple(
        x.model_copy(update={"passage_id": note.paragraph_id}) for x in asks
    )
    found = NoteFindings(
        note_id=note.note_id, mentions=(mention,), suggestions=suggestions
    )
    await world.findings.store(OWNER, found)


def is_it(
    name: str, *, note: UUID | None = None, item: UUID | None = None
) -> NewSuggestion:
    return NewSuggestion(
        kind=FoundKind.PERSON,
        name=name,
        passage_id=uuid4(),
        quote=name,
        target_note_id=note,
        target_entity_id=item,
    )


async def item_of(world: World, note: Stored) -> UUID:
    (mention,) = (await world.findings.of_note(OWNER, note.note_id)).mentions
    return mention.entity_id


async def people(world: World) -> dict[UUID, tuple[str, UUID]]:
    """Each mention's note, with the name and item it counts as."""
    async with world.database.transaction() as session:
        graph = await read_graph_archive(session, OWNER)
    shown: dict[UUID, tuple[str, UUID]] = {}
    for mention in graph.mentions:
        found = await world.findings.of_note(OWNER, mention.note_id)
        (one,) = found.mentions
        shown[mention.note_id] = (one.name, one.entity_id)
    return shown


async def questions(world: World) -> tuple[Question, ...]:
    return await Questions(world.database).open(OWNER)


def test_revw_2_splitting_puts_every_mention_back(run: Run) -> None:
    async def scenario(world: World) -> None:
        full = await found_in(world, "Ada Okafor spoke.", "Ada Okafor")
        short = await found_in(world, "Ada walked.", "Ada")
        keep, other = await item_of(world, full), await item_of(world, short)
        before = await people(world)
        merging = Merging(world.database)

        await merging.merge(OWNER, keep, other)

        assert set((await people(world)).values()) == {("Ada Okafor", keep)}
        # Reading either note again keeps the merge.
        await store(world, short, "Ada")
        assert set((await people(world)).values()) == {("Ada Okafor", keep)}
        (known,) = await KnownItems(world.database).in_world(
            OWNER, MAIN_WORLD_ID, uuid4()
        )
        assert (known.name, known.also) == ("Ada Okafor", ("Ada",))
        # And so does a new note matched to the pair.
        later = await found_in(world, "Ada again.", "Ada", entity_id=keep)

        await merging.split_apart(OWNER, other)

        assert await people(world) == {**before, later.note_id: ("Ada", other)}

    run(scenario)


def test_an_item_whose_own_notes_went_stays_under_its_name(run: Run) -> None:
    async def scenario(world: World) -> None:
        full = await found_in(world, "Ada Okafor spoke.", "Ada Okafor")
        short = await found_in(world, "Ada walked.", "Ada")
        keep, other = await item_of(world, full), await item_of(world, short)
        await Merging(world.database).merge(OWNER, keep, other)

        await NoteDeletion(world.database).delete(OWNER, full.note_id)
        assert await people(world) == {short.note_id: ("Ada Okafor", keep)}

        await NoteDeletion(world.database).delete(OWNER, short.note_id)
        assert await world.names() == []

    run(scenario)


def test_removing_a_merged_item_and_taking_it_back(run: Run) -> None:
    async def scenario(world: World) -> None:
        full = await found_in(world, "Ada Okafor spoke.", "Ada Okafor")
        short = await found_in(world, "Ada walked.", "Ada")
        keep, other = await item_of(world, full), await item_of(world, short)
        await Merging(world.database).merge(OWNER, keep, other)
        (listed,) = (
            await FoundLists(world.database).of_note(OWNER, short.note_id)
        ).items

        await world.findings.reject_mention(OWNER, listed.places[0].mention_id)
        await store(world, short, "Ada")
        assert (await world.findings.of_note(OWNER, short.note_id)).mentions == ()

        places = tuple(
            RemovedPlace(passage_id=x.passage_id, quote=x.quote, as_name=x.as_name)
            for x in listed.places
        )
        removed = RemovedItem(
            entity_id=listed.entity_id,
            kind=listed.kind,
            name=listed.name,
            places=places,
        )
        await PuttingBack(world.database).item(OWNER, short.note_id, removed)

        (mention,) = (await world.findings.of_note(OWNER, short.note_id)).mentions
        assert (mention.name, mention.as_name) == ("Ada Okafor", "Ada")
        assert mention.entity_id == keep

    run(scenario)


def test_stor_2_two_worlds_are_never_merged(run: Run) -> None:
    async def scenario(world: World) -> None:
        real = await found_in(world, "Priya called.", "Priya")
        story = await found_in(world, "Priya ran.", "Priya")
        async with world.database.transaction() as session:
            await move_to_world(session, OWNER, [story.note_id], uuid4())
        one, two = await item_of(world, real), await item_of(world, story)
        before = await people(world)

        with pytest.raises(FoundAcrossWorldsError):
            await Merging(world.database).merge(OWNER, one, two)
        with pytest.raises(IntegrityError, match="in one world can be merged"):
            async with world.database.transaction() as session:
                await session.execute(
                    text("UPDATE entity SET merged_into = :one WHERE id = :two"),
                    {"one": one, "two": two},
                )
        # Nor offered.
        await store(world, real, "Priya", is_it("Priya", item=two))
        await store(world, real, "Priya", is_it("Priya", note=story.note_id))

        assert await questions(world) == ()
        assert await people(world) == before

    run(scenario)


def test_moving_a_note_to_another_world_undoes_a_merge(run: Run) -> None:
    async def scenario(world: World) -> None:
        full = await found_in(world, "Ada Okafor spoke.", "Ada Okafor")
        short = await found_in(world, "Ada walked.", "Ada")
        keep, other = await item_of(world, full), await item_of(world, short)
        await Merging(world.database).merge(OWNER, keep, other)

        async with world.database.transaction() as session:
            await move_to_world(session, OWNER, [short.note_id], uuid4())

        assert await people(world) == {
            full.note_id: ("Ada Okafor", keep),
            short.note_id: ("Ada", other),
        }

    run(scenario)


def test_a_merge_moves_worlds_with_all_its_notes(run: Run) -> None:
    async def scenario(world: World) -> None:
        full = await found_in(world, "Ada Okafor spoke.", "Ada Okafor")
        short = await found_in(world, "Ada walked.", "Ada")
        keep, other = await item_of(world, full), await item_of(world, short)
        await Merging(world.database).merge(OWNER, keep, other)
        # The kept item is now only what was merged into it.
        await NoteDeletion(world.database).delete(OWNER, full.note_id)

        async with world.database.transaction() as session:
            await move_to_world(session, OWNER, [short.note_id], uuid4())

        assert await people(world) == {short.note_id: ("Ada Okafor", keep)}

    run(scenario)


def test_splitting_by_hand_and_merging_again(run: Run) -> None:
    async def scenario(world: World) -> None:
        first = await found_in(world, "Sam called.", "Sam")
        sam = await item_of(world, first)
        second = await found_in(world, "Sam sang.", "Sam", entity_id=sam)
        merging = Merging(world.database)
        for wrong in ([], [first.note_id, second.note_id], [uuid4()]):
            with pytest.raises(CannotSplitError):
                await merging.split(OWNER, sam, frozenset(wrong))

        new = await merging.split(OWNER, sam, frozenset({second.note_id}))

        assert await item_of(world, second) == new
        # It is remembered, so the same question is not asked.
        await store(world, second, "Sam", is_it("Sam", item=sam))
        assert await questions(world) == ()
        await merging.merge(OWNER, sam, new)
        assert await item_of(world, second) == sam
        with pytest.raises(CannotMergeError):
            await merging.merge(OWNER, sam, new)

    run(scenario)


def test_yes_to_an_item_merges_and_can_be_taken_back(run: Run) -> None:
    async def scenario(world: World) -> None:
        full = await found_in(world, "Ada Okafor spoke.", "Ada Okafor")
        keep = await item_of(world, full)
        short = await found_in(world, "Ada walked.", "Ada", is_it("Ada", item=keep))
        other = await item_of(world, short)
        (asked,) = await questions(world)
        assert asked.target_name == "Ada Okafor"
        answers = Answers(world.database)

        await answers.approve(OWNER, asked.suggestion_id)

        assert await item_of(world, short) == keep
        assert await questions(world) == ()
        await answers.take_back(OWNER, asked.suggestion_id)
        assert await item_of(world, short) == other
        assert await questions(world) == (asked,)

        await answers.reject(OWNER, asked.suggestion_id)
        await store(world, short, "Ada", is_it("Ada", item=keep))
        assert await questions(world) == ()
        with pytest.raises(SuggestionNotFoundError):
            await answers.approve(OWNER, asked.suggestion_id)

    run(scenario)


def test_yes_to_a_note_links_it_and_reading_again_keeps_it(run: Run) -> None:
    async def scenario(world: World) -> None:
        target = await world.note("The minister")
        ask = is_it("minister", note=target.note_id)
        note = await found_in(world, "The minister signed.", "minister", ask)
        assert await world.links.outgoing(OWNER, note.note_id) == ()
        lists = FoundLists(world.database)
        shown = await lists.of_note(OWNER, note.note_id)
        # Asked once, not also listed as an unknown person.
        assert (len(shown.questions), shown.items) == (1, ())
        answers = Answers(world.database)
        asked = shown.questions[0].suggestion_id

        await answers.approve(OWNER, asked)
        await store(world, note, "minister")

        (link,) = await world.links.outgoing(OWNER, note.note_id)
        assert link.link.to_note_id == target.note_id
        assert (await lists.of_note(OWNER, note.note_id)).items == ()
        await answers.take_back(OWNER, asked)
        assert await world.links.outgoing(OWNER, note.note_id) == ()
        assert await world.decisions() == 0

    run(scenario)


def test_a_refused_note_is_not_linked_later(run: Run) -> None:
    async def scenario(world: World) -> None:
        target = await world.note("The minister")
        ask = is_it("minister", note=target.note_id)
        note = await found_in(world, "The minister signed.", "minister", ask)
        (asked,) = await questions(world)
        await Answers(world.database).reject(OWNER, asked.suggestion_id)

        link = NewAiLink(
            to_note_id=target.note_id,
            passage_id=note.paragraph_id,
            quote="minister",
        )
        await world.findings.store(
            OWNER, NoteFindings(note_id=note.note_id, links=(link,))
        )

        assert await world.links.outgoing(OWNER, note.note_id) == ()

    run(scenario)


def test_another_account_cannot_answer_merge_or_split(run: Run) -> None:
    async def scenario(world: World) -> None:
        full = await found_in(world, "Ada Okafor spoke.", "Ada Okafor")
        keep = await item_of(world, full)
        short = await found_in(world, "Ada walked.", "Ada", is_it("Ada", item=keep))
        other = await item_of(world, short)
        (asked,) = await questions(world)
        answers, merging = Answers(world.database), Merging(world.database)

        assert await Questions(world.database).open(OTHER) == ()
        for act in (answers.approve, answers.reject, answers.take_back):
            with pytest.raises(SuggestionNotFoundError):
                await act(OTHER, asked.suggestion_id)
        with pytest.raises(EntityNotFoundError):
            await merging.merge(OTHER, keep, other)
        with pytest.raises(EntityNotFoundError):
            await merging.split_apart(OTHER, other)
        with pytest.raises(EntityNotFoundError):
            await merging.split(OTHER, keep, frozenset({full.note_id}))

    run(scenario)


def test_deleting_a_note_removes_its_questions(run: Run) -> None:
    async def scenario(world: World) -> None:
        target = await world.note("The minister")
        ask = is_it("minister", note=target.note_id)
        await found_in(world, "The minister signed.", "minister", ask)

        await NoteDeletion(world.database).delete(OWNER, target.note_id)

        async with world.database.transaction() as session:
            assert (await read_graph_archive(session, OWNER)).suggestions == ()

    run(scenario)
