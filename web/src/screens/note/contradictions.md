# Possible contradictions on a note

Part of the [writing screen](README.md). It follows the
[status design](../../../../docs/design/screens/status/note.html): a warning
above the text of a canon note, with a quote from each note.

## The files

- [Contradictions.tsx](Contradictions.tsx): the warning and its two answers.
- [useContradictions.ts](useContradictions.ts): reading them, again every 10
  seconds and when a status is chosen.
- [contradictionApi.ts](contradictionApi.ts): the calls.

## Decisions

- It is on the note, not in the review queue.
- With none, or if they cannot be read, nothing shows.
- "Make this note a draft" does so in each space where both notes are canon.
- The other note's quote comes first, and links to its paragraph.

## Tests

[Contradictions.test.tsx](Contradictions.test.tsx), and
[contradictions.spec.ts](../../../e2e/contradictions.spec.ts) by keyboard alone.
The rules behind it are [the server's](../../../../server/sonder/graph/contradictions.md).
