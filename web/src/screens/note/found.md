# Found in this note

Part of the [writing screen](README.md), and of the daily page. The Details panel
lists what AI found, following the
[design](../../../../docs/design/screens/ai/found.html).

## The files

- [FoundInNote.tsx](FoundInNote.tsx): the list and where AI is with the note.
  [FoundRows.tsx](FoundRows.tsx): one row.
- [useFound.ts](useFound.ts): reading it again and sending your answers.
  [foundApi.ts](foundApi.ts): the calls.
- [AiMark](../../shared/AiMark.tsx): the mark on anything AI made, also in
  "Linked here" and on the [map](map/README.md).
- [linksChanged.ts](../../shared/linksChanged.ts): the panel and the map tell
  each other when a link changes.

## Rules that must stay true

1. A note is made only when you press "Make a note".
2. A note named out of a private sentence is made just as private.
3. Every answer can be undone while the panel stays open.
4. An answer that arrives late never moves the focus from where you put it.

## Decisions

- The list is read again every ten seconds, as nothing says when AI has read.
- An item named like this note, or like one it already links to, is not listed:
  it has its note, and "Make a note" would make a second one.
- "Is this your note?" is asked for a doubtful match with a note. One between
  two found items waits for the review queue (issue 164).
- "Linked here" offers "Remove link" only if AI made every link from that note.

## Tests

[FoundInNote.test.tsx](FoundInNote.test.tsx) covers each state and answer, and
[found.spec.ts](../../../e2e/found.spec.ts) the keyboard, and that a no survives
an edit.
