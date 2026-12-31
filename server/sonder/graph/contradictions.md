# Possible contradictions

Part of the [graph module](README.md). Two quotes from two canon notes that may
not both be true. AI finds them
([how](../extraction/contradictions.md)) and you decide. The note shows them.

## Public functions

From [contradiction_service.py](contradiction_service.py):

| Method | Does |
| --- | --- |
| `Contradictions.of_note(owner, note_id, canon_beside)` | The open ones, seen from that note |
| `Contradictions.store_in(session, owner, note_id, asked, found)` | Saves a check |
| `dismiss`, `take_back` | "Not a contradiction", and undoing it |
| `withdraw(session, owner, note_id)` | Removes the words of a note marked "no AI" |

The endpoints are in
[api/features/contradictions.py](../api/features/contradictions.py).

## Rules that must stay true

1. One shows only while both notes are canon together, both quotes are still in
   their paragraphs, and AI may read both.
2. A dismissed one is not stored again for the same paragraphs and words.
3. No account can see or change another's, and the database refuses a note of
   another owner on either side.
4. Deleting either note removes it.

## Decisions

- They show on the note, not in the review queue, as the approved
  [design](../../../docs/design/screens/status/note.html) has it.
- Whether notes are canon belongs to spaces, a module in the same layer, so the
  caller passes it in.
- A draft note hides them and keeps them, so canon again brings them back.
- Marking a note "no AI" removes the open ones. Dismissals stay, without words.
- They are exported, dismissals too.
- It is in no set of AI results: reading everything again leaves it alone.

## Tests

[test_contradicting.py](../../tests/extraction/test_contradicting.py), through
the task that fills the table.
