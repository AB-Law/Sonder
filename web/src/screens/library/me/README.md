# Me

The first tab of the Library (#library/me): connections between notes, with a
quote from each, to keep or reject. It opens at [MeTab.tsx](MeTab.tsx) and
follows the [Me design](../../../../../docs/design/screens/me/me.html).

## Decisions

- While AI on this computer is off, new connections from private notes are not
  shown. Kept ones stay.
- "No AI is running" means the local model is off and there is no cloud key.
- While AI is looking, the list is read again every 5 seconds. The design's
  count of notes compared is left out, because the server does not have it.
- The date under a quote is when that note was last edited.
- After Keep or Reject the keyboard moves to Undo.

## Tests

[MeTab.test.tsx](MeTab.test.tsx) covers the empty, waiting, failed and local
model off states, and [me.spec.ts](../../../../e2e/me.spec.ts) keeps and rejects
by keyboard.
