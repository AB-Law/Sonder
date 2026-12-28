# Inbox

Thoughts captured without a title or type, waiting to be sorted. Each one is an
ordinary note, so it is read, saved and searched like any other.

## Public functions

`Inbox` in [service.py](service.py).

| Method | Does |
| --- | --- |
| `capture(owner, NewNote)` | Stores a note and lists it in the Inbox |
| `waiting(owner)` | Lists the thoughts not sorted yet, newest first |
| `sort(owner, note_id, Sorting)` | Takes a thought out of the Inbox |

`NoteReferences.inbox_notes(owner, note_ids)` says which notes are in the Inbox.

## The files

- [inbox_service.py](inbox_service.py): capturing, listing and sorting, with the
  data in [inbox_schemas.py](inbox_schemas.py).
- [inbox_title.py](inbox_title.py): putting a title above the words.
- [inbox_repository.py](inbox_repository.py) and
  [inbox_tables.py](inbox_tables.py): the `inbox_note` table, added by
  [issue59](../../migrations/versions/issue59_inbox_notes.py).

## Rules that must stay true

1. A note listed in `inbox_note` is Inbox text, so it is private.
2. A note and its listing are saved together, or neither is.
3. No account can see, capture over or sort another's notes.
4. Sorting does all that was asked for or nothing, and no earlier text is lost.

## Decisions

- Being listed in `inbox_note` is what marks a note private. There is no second
  flag that could disagree.
- The same capture sent twice is stored once.
- Capturing under the ID of a note that is not in the Inbox is refused.
- A title is a level 1 heading added above the words, as a new version, because
  a note is named by its first words. Without a title the text is untouched.
- Sorting a note that is not waiting is refused.
- There is no deleting yet.

## Tests

[test_inbox.py](../../tests/notes/test_inbox.py) covers capturing, and
[test_inbox_sorting.py](../../tests/notes/test_inbox_sorting.py) listing,
sorting and two accounts. The endpoints are in [tests/api](../../tests/api/test_inbox.py).
