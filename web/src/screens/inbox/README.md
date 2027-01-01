# Inbox screen

Captured thoughts waiting to be sorted, at `/#inbox`. Follows the
[design](../../../../docs/design/screens/inbox/inbox.html).

## What it does

- Lists every thought with all of its words, newest first. A thought captured
  while the screen is open appears.
- Open goes to the thought as a note, to fix its words. Delete moves it to the
  bin, after asking.
- Sort gives an optional title, space, type, collection and labels, and moves
  the note to the Library. A separate space takes it into its world.
- A [suggested space](../../shared/SpaceSuggestion.tsx) shows until one is
  chosen. Accept only fills in the choice.
- On a thought's Sort button, J, K and the arrows move and E sorts.

## Decisions

- A title is added as a heading above the words, in a new version. Notes are
  named by their first words, so nothing else had to change.
- The space is joined in the same transaction as the sort: both or neither.
- The title starts empty, so the words are not written twice by accident.
- The letter keys work only on the list, so speech input cannot set them off
  elsewhere (WCAG 2.1.4).
- From the design, not built yet: who may read it. A delete is undone from
  the bin.

## Tests

[InboxScreen.test.tsx](InboxScreen.test.tsx) covers loading, empty, error and
sorting. [inbox.spec.ts](../../../e2e/inbox.spec.ts) runs it in a browser.
