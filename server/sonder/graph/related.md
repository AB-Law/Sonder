# Related notes

Part of the [graph module](README.md). A related note is an AI link that says
why, with a quote from each note. [Extraction](../extraction/relating.md) finds
them.

## Public functions

The `RelatedNotes` class, from [related_service.py](related_service.py).

| Method | Does |
| --- | --- |
| `of_note(owner, note_id)` | Related notes, whichever end the link starts at |
| `compared(owner, note_id)` | What need not be compared again |
| `store_in(session, owner, note_id, found, stale)` | Adds and removes links |

`Links.remove` on such a link rejects the pair for good.
`RelatedUndo.put_back`, in [related_undo_service.py](related_undo_service.py),
takes that back and restores the link with its reason. The endpoints are in
[api/features/related.py](../api/features/related.py).

## Rules that must stay true

1. A related note is shown only while both quotes are in their paragraphs.
2. The reason is as private as the more private of the two paragraphs. This is
   worked out when read.
3. A rejected pair does not come back.

## Decisions

- They are rows of `link` with origin `ai` and a reason, added by migration
  [issue161](../../migrations/versions/issue161_keep_why_ai_thinks_two_notes_are_related.py).
  They are exported and restored with the other links.
- They are not listed under what was found in a note.
- Notes with an "Is this your note?" between them are not compared.
- If the text later names the other note, the link becomes an ordinary AI link.
  Renaming one makes it yours, and drops the reason.
- They are not among a note's backlinks: the
  [panel](../../../web/src/screens/note/related.md) lists them on their own. The
  [map](../../../web/src/screens/note/map/README.md) asks for them too.

## Tests

[test_relating.py](../../tests/extraction/test_relating.py), and the endpoints
with two accounts in
[test_related_api.py](../../tests/graph/test_related_api.py).
