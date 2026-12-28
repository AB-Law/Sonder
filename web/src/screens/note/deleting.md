# Deleting a note

Part of the [writing screen](README.md). "Delete note" is at the foot of Details.
A daily page's Details has none.

## The files

- [DeleteNote.tsx](DeleteNote.tsx): the button, the question and the delete.

## Rules that must stay true

1. Nothing is deleted before the writer confirms.
2. A deleted note is never sent again.

## Decisions

- Deleting needs a connection. Once done, the browser drops what it had still to
  send for the note, and the server refuses anything that arrives later.
- Other notes keep the words of a link to it, marked "(deleted)".

## Tests

[DeleteNote.test.tsx](DeleteNote.test.tsx) covers unsent changes and no answer,
and [delete.spec.ts](../../../e2e/delete.spec.ts) the whole delete.
