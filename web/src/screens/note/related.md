# Related notes on the screen

Part of the [writing screen](README.md), and of the daily page. The Details panel
lists [related notes](../../../../server/sonder/graph/related.md), following the
[design](../../../../docs/design/screens/ai/found.html).

## The files

- [RelatedNotes.tsx](RelatedNotes.tsx): the list, and where AI is with it.
- [useRelated.ts](useRelated.ts): reading it again every ten seconds.
  [relatedApi.ts](relatedApi.ts): the calls.
- [useAnswers.ts](useAnswers.ts): answering in place with a way back, shared with
  [Found in this note](found.md).

## Decisions

- The name opens the other note at its sentence. "Here" shows yours in this one.
- "Not related" can be undone while the panel stays open.
- Related notes are not listed again under "Linked here".
- "Waiting for AI on this computer" is said only while that model is off.

## Tests

[RelatedNotes.test.tsx](RelatedNotes.test.tsx) covers each state, "Not related"
and undo, and [related.spec.ts](../../../e2e/related.spec.ts) the keyboard.
