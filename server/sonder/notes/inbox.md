# Inbox

Thoughts captured without a title or type, waiting to be sorted. Each one is an
ordinary note, so it is read, saved and searched like any other.

## Public functions

`Inbox` in [service.py](service.py).

| Method | Does |
| --- | --- |
| `capture(owner, NewNote)` | Stores a note and lists it in the Inbox |

`NoteReferences.inbox_notes(owner, note_ids)` says which notes are in the Inbox.

## The files

- [inbox_service.py](inbox_service.py): capturing.
- [inbox_repository.py](inbox_repository.py) and
  [inbox_tables.py](inbox_tables.py): the `inbox_note` table, added by
  [issue59](../../migrations/versions/issue59_inbox_notes.py).

## Rules that must stay true

1. A note listed in `inbox_note` is Inbox text, so it is private.
2. A note and its listing are saved together, or neither is.
3. No account can see or capture over another's notes.

## Decisions

- Being listed in `inbox_note` is what marks a note private. There is no second
  flag that could disagree.
- The same capture sent twice is stored once.
- Capturing under the ID of a note that is not in the Inbox is refused.
- There is no list of the Inbox and no sorting yet:
  [Sort the Inbox](https://github.com/AB-Law/Sonder/issues/61).

## Tests

[test_inbox.py](../../tests/notes/test_inbox.py) covers capturing and two
accounts. The endpoint is in [tests/api](../../tests/api/test_inbox.py).
