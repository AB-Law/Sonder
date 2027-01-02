# Deleting a note

"Delete" moves a note to the [bin](../library/README.md) for 30 days.

Part of the [writing screen](README.md). "Delete note" is at the foot of Details.
On a [daily page](../today/README.md) it is "Delete page", and the question
names the date.

## The files

- [DeleteNote.tsx](DeleteNote.tsx): the button, the question and the delete.

## Rules that must stay true

1. Nothing is deleted before the writer confirms.
2. A deleted note is never sent again.

## Decisions

- What was still to be sent goes first, so the bin holds all of the note.
- Deleting needs a connection. Once done, the browser drops what it had still to
  send for the note, and the server refuses anything that arrives later.
- Other notes keep the words of a link to it, marked "(deleted)".
- Deleting a daily page goes Home, because staying would at once make a new empty
  page for that day.

## Tests

[DeleteNote.test.tsx](DeleteNote.test.tsx) covers unsent changes and no answer,
and [delete.spec.ts](../../../e2e/delete.spec.ts) the whole delete, of a note
and of a daily page.
[test_journal_deletion.py](../../../../server/tests/library/test_journal_deletion.py)
checks that nothing of a deleted page is left.
