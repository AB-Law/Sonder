# Two versions screen

Two versions of a note, at `/notes/<id>/conflict`: read both and keep one. It
follows the [conflict design](../../../../docs/design/screens/conflict/conflict.html).
The note says when there is a choice to make, with a link here.

## The files

- [ConflictScreen.tsx](ConflictScreen.tsx): loading, failed, offline and after.
- [Sides.tsx](Sides.tsx): the two texts, with the lines only one has highlighted
  by [compare.ts](../../shared/compare.ts).
- [useChoose.ts](useChoose.ts), [conflictApi.ts](conflictApi.ts): the calls.
  [ConflictPage.tsx](../../ConflictPage.tsx) hands this screen what it needs
  from the [writing screen](../note/README.md).

## Rules that must stay true

1. Choosing removes nothing. The other version stays in the history.
2. A choice with no answer is sent again with the same ID.
3. Nothing is chosen while this browser holds unsent writing for the note.

## Decisions

- Versions do not record the device, so the design's "This laptop" and "Phone"
  read "Saved last" and "The other one", with when each reached Sonder.
- With more than two, they are chosen between one pair at a time.

## Tests

[ConflictScreen.test.tsx](ConflictScreen.test.tsx) covers loading, empty, errors
and choosing, and [conflict.spec.ts](../../../e2e/conflict.spec.ts) SAVE-4.
