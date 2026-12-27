# Tags and collections

Part of [notes](README.md). Both are a named group of notes. A tag is a label on
a note. A collection is a set of notes you pick. Today they work the same way.

## Public functions

`NoteGroups(database, kind)` in [service.py](service.py), one for each kind.

| Method | Does |
| --- | --- |
| `all(owner)` | Every group of this kind, by name |
| `create(owner, NewGroup)` | Stores a group |
| `remove(owner, group_id)` | Deletes the group, not its notes |
| `add_note(owner, group_id, note_id)` | Puts a note in |
| `remove_note(owner, group_id, note_id)` | Takes a note out |
| `notes(owner, group_id)` | The notes and their names, in the order added |
| `of_note(owner, note_id)` | The groups a note is in |

Endpoints are under `/tags` and `/collections`: [api/groups.py](../api/groups.py).

## Tables

`note_group` holds tags and collections, told apart by `kind`.
`note_group_member` says which note is in which.

## Rules that must stay true

1. Removing a tag or collection never removes or changes a note.
2. No account can read or change another's groups, or put another's note in one.
   The database refuses it too.

## Decisions

- One pair of tables serves both, as nothing differs between them yet. A
  collection that needs more, such as its own order, can get its own columns.
- Names ignore capitals: "Work" and "work" are one tag. A tag and a collection
  may have the same name.
- The device chooses the ID, so a group sent twice is stored once.
- Groups cannot yet be renamed.
- Changing a group adds no note version and queues no job.

## Tests

[test_groups.py](../../tests/notes/test_groups.py) covers both kinds and two
accounts. The endpoints are in [tests/api](../../tests/api/test_groups.py).
