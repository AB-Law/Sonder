# Status labels

Each note in a space is a draft, canon or discarded.
[statuses.py](statuses.py) reads and sets it, and
[api/statuses.py](../api/statuses.py) has the endpoints.

| Method | Does |
| --- | --- |
| `Statuses.of_note(owner, note_id)` | The note's status in each space with labels on |
| `Statuses.set(owner, space_id, note_id, change)` | Sets it; the note must be in the space |
| `CanonNotes.beside(owner, note_id)` | Other canon notes of the spaces where it is canon, from [canon_service.py](canon_service.py) |

## Rules that must stay true

1. Switching a space's labels off hides them and changes none.
2. No account can read or set another's.

## Decisions

- The status belongs to the note's place in one space, so a note in two shared
  spaces can be canon in one and a draft in the other.
- Every note starts as a draft. Taking it out of a space forgets its status
  there, and so does moving it into a separate space.
- The overview gives a status only while the space's labels are on.
- It is exported with the space's members. A file without it restores as draft.

## Tests

[test_statuses.py](../../tests/spaces/test_statuses.py), and
[test_canon.py](../../tests/spaces/test_canon.py) for which notes are canon together.
