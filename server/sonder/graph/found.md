# What AI found

Part of the [graph module](README.md). It stores the people, places, ideas and
links found in a note. It calls no model: whoever read the note hands them over.

## Public functions

The `Findings` class, from [service.py](service.py).

| Method | Does |
| --- | --- |
| `store(owner, NoteFindings)` | Replaces what one note holds with this |
| `store_in(session, owner, NoteFindings)` | The same, in the caller's transaction |
| `of_note(owner, note_id)` | Found items and AI links, each with its privacy level |
| `reject_mention(owner, mention_id)` | Removes an item from a note for good |

`KnownItems` lists one world's items for [matching](../extraction/matching.md),
and what you rejected in a note.

A found item (`entity`) is a person, place or idea. A `mention` says where it
appears: the note, the paragraph and words copied from it. AI links are rows of
the `link` table with origin `ai`.

`FoundLists(database).of_note(owner, note_id)` is what the Details panel lists,
and `PuttingBack` undoes a rejection: it restores only what you did reject. The
routes are in [api/found.py](../api/found.py), and where AI is with a note comes
from [note_state.py](../extraction/note_state.py).

## The files

- [findings.py](findings.py): the `Findings` class.
- [found_storing.py](found_storing.py): replacing one note's findings.
- [decisions.py](decisions.py): your rejections.
- [found_list.py](found_list.py): the panel's list.
- [putting_back.py](putting_back.py): undoing a rejection.
- [found_rules.py](found_rules.py): when two names are the same.
- [found_repository.py](found_repository.py): the queries.
- [found_tables.py](found_tables.py) and [found_schemas.py](found_schemas.py):
  the tables and the data, made by migration
  [issue157](../../migrations/versions/issue157_found_items.py).

## Rules that must stay true

1. All of a note's findings are stored, or none.
2. A quote must be in its paragraph.
3. A rejected link or item does not come back.
4. AI never changes, removes or repeats a link of yours, and makes no note.
5. A found item is in one world, and so are both ends of an AI link.
6. A finding is as private as what it came from. It is worked out when read, so
   changing a note's setting applies at once.

## Decisions

- Storing the same findings again changes nothing, and keeps the IDs.
- With no match given, a name is a new item, unless this note already had one
  of that kind and name. Items are never merged here, only by
  [an answer or by hand](merging.md).
- A [merged](merging.md) item is shown as one, under the name of the one kept.
- An item no note mentions is removed, with its name, unless one merged into it
  is still mentioned.
- Removing an AI link rejects the pair of notes, whichever way round and
  whatever kind. Renaming one makes it yours, and takes it off its paragraph, so
  the editor does not remove it as a link missing from the text.
- A rejected item is that kind and name in that note. Capitals and spacing do
  not matter.
- When a note moves to another world its items move with it. One that other
  notes still mention is parted in two, by the database.
- Deleting a note removes its mentions, links, rejections and questions.
- An AI link whose paragraph is gone is not readable by any model.

## Tests

[test_findings.py](../../tests/graph/test_findings.py) covers REVW-1, all or
nothing, two accounts, worlds, privacy and deletion, and
[test_found.py](../../tests/api/test_found.py) the panel's routes.
