# Spaces

Spaces, their templates, status and timelines. A story is one use of a space.
It is in the knowledge layer. So far it holds spaces, the notes in them and
their switches.

## Public functions

Other modules use only [service.py](service.py): the `Spaces` class and the data
and errors in [schemas.py](schemas.py).

| Method | Does |
| --- | --- |
| `all(owner)`, `get(owner, space_id)` | The owner's spaces, oldest first; one of them |
| `create(owner, NewSpace)` | Makes a space from a template |
| `switch(owner, space_id, Switches)` | Turns status and timeline on or off |
| `remove(owner, space_id)` | Deletes the space, not its notes or types |
| `add_note`, `remove_note` | Puts a note in a space, or takes it out |
| `notes(owner, space_id)` | The notes in a space, with their names |
| `of_note(owner, note_id)` | The spaces a note is in |

For other modules' transactions: `read_spaces_archive`, `restore_spaces_archive`
and `holds_spaces` serve export and import, and `forget_note` serves deletion.

## The files

- [templates.py](templates.py) reads the data files in
  [template_files](template_files/story.json).
- [tables.py](tables.py): the `space` and `space_member` tables, made by
  migration [issue170](../../migrations/versions/issue170_spaces.py).
- [repository.py](repository.py): their queries. [archive.py](archive.py):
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
4. Removing a space changes and removes no note.

## Decisions

- Only the built-in templates. Saving your own comes later.
- A template's note types are ordinary types of the owner, with no fields. One
  of the same name, in the same capitals, is used again.
- Overview blocks are kept on the space, in order. A block names a note type.
  They cannot be changed yet.
- A note can be in several spaces. Two spaces may have the same name.
- The device chooses the space ID, so a space sent twice is made once.
- Separate worlds are not built yet: every note is still in the main world.

## Tests

[tests/spaces](../../tests/spaces/test_spaces.py) covers SPCE-3 through the API,
the templates, removing a space and two accounts. Still to come: SPCE-1, SPCE-2
and STOR-1 to STOR-7.

## Where to look next

- [How the backend fits together](../../README.md)
