# Spaces

Spaces, their templates, status and timelines. A story is one use of a space.
It is in the knowledge layer. So far it holds spaces, the notes in them,
their switches, [separate worlds](separate_worlds.md), [status labels](status.md) and their
[timelines](timeline.md).

## Public functions

Other modules use only [service.py](service.py): the `Spaces` and `Timeline`
classes (and `Statuses`, see [status.md](status.md)), and the data and errors in [schemas.py](schemas.py) and
[timeline_schemas.py](timeline_schemas.py).

| Method | Does |
| --- | --- |
| `all(owner)`, `get(owner, space_id)` | The owner's spaces, oldest first; one of them |
| `create(owner, NewSpace)` | Makes a space from a template, with the writer's own kinds, switches and description |
| `SpaceAbout.describe`, `of_notes` | Changes what a space is about, or reads it for AI, in [about_service.py](about_service.py) |
| `rename(owner, space_id, Renaming)` | Gives the space a new name |
| `switch(owner, space_id, Switches)` | Turns status and timeline on or off |
| `arrange(owner, space_id, Arrangement)` | Replaces the overview blocks |
| `overview(owner, space_id)` | The blocks, each with its notes as they are now |
| `remove(owner, space_id)` | Deletes the space, not its notes or types |
| `add_note`, `remove_note` | Puts a note in a space, or takes it out |
| `joining(space_id)` | `add_note` inside another transaction, for the Inbox |
| `notes(owner, space_id)` | The notes in a space, with their names |
| `of_note(owner, note_id)` | The spaces a note is in |

For other modules' transactions: `read_spaces_archive`, `restore_spaces_archive`
and `holds_spaces` serve export and import, and `forget_note` serves deletion.

## The files

- [templates.py](templates.py) reads the data files in
  [template_files](template_files/story.json).
- [tables.py](tables.py): the `space` and `space_member` tables, made by
  migrations [issue170](../../migrations/versions/issue170_spaces.py) and
  [issue171](../../migrations/versions/issue171_separate_worlds.py).
- [separation.py](separation.py): what goes into a separate world.
- [overview.py](overview.py): what each block lists.
- [repository.py](repository.py): the queries. [archive.py](archive.py):
  export, import and deletion.
- Endpoints: [api/spaces.py](../api/spaces.py).

## Templates

| Template | Note types and overview blocks | Status, timeline |
| --- | --- | --- |
| Story | Character, Place, Plotline, Theme | off |
| Research | Question, Source, Claim | off |
| Blank | none | off |

## Rules that must stay true

1. Each object belongs to one world: real life, or a space's own.
2. Nothing is merged across worlds, and the database must refuse it too.
3. No account can see or change another's spaces, and the database refuses a
   note and a space of different owners in one membership.
4. Removing a space changes and removes no note, so a separate space has to be
   emptied first.

## Decisions

- The app sets a space up by hand, on the blank template. Story and Research
  stay for spaces made before, and for other callers.
- A description is at most 2,000 characters. Changing it reads no note again;
  AI gets the new one the next time it reads.
- `models_knowing_spaces` gives the AI models that are told descriptions.
- A template's note types are ordinary types of the owner, with no fields. One
  of the same name, in the same capitals, is used again.
- Overview blocks are kept on the space, in order. A block names a note type,
  and each type has one block at most. Adding, removing and moving all send the
  whole list, so sending it twice changes nothing.
- A block's list is not saved. It is the space's notes of that type, in the
  order they were put in the space, read each time.
- A note can be in several spaces. Two spaces may have the same name.
- The device chooses the space ID, so a space sent twice is made once.
- What the graph knows about links is handed to `Spaces`, as the two modules
  share a layer.

## Tests

[tests/spaces](../../tests/spaces/test_spaces.py) covers SPCE-3 through the API,
the templates, removing a space and two accounts.
[test_overview.py](../../tests/spaces/test_overview.py) covers the blocks.
[test_worlds.py](../../tests/spaces/test_worlds.py) covers SPCE-1, SPCE-2,
STOR-1 and STOR-2. [test_timeline.py](../../tests/spaces/test_timeline.py)
and [test_timeline_order.py](../../tests/spaces/test_timeline_order.py) cover the
timeline and STOR-7. Still to come: STOR-3 to STOR-6.

## Where to look next

- [How the backend fits together](../../README.md)
