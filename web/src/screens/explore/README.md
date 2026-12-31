# Explore

The graph around one note, at `/#explore/<id>`, after the
[graph design](../../../../docs/design/screens/graph/README.md). The note screen's
"Explore" button leads here. It draws and lists with the
[shared graph](../../shared/graph/README.md), from
[GET /notes/{id}/near](../../../../server/sonder/graph/near.md).

## The files

- [ExploreScreen.tsx](ExploreScreen.tsx): loading, failed, not there and empty.
- [Explorer.tsx](Explorer.tsx): the zoom and List buttons, the keys, and "the
  next ones".
- [PickedPanel.tsx](PickedPanel.tsx) with [usePicked.ts](usePicked.ts): the
  chosen note or link.
- [useFind.ts](useFind.ts): search by name. A match on another page opens it.
- [exploreApi.ts](exploreApi.ts): the calls.

## Rules that must stay true

1. No more than one page of 500 notes is ever drawn.
2. Every link shows its source sentence, or says why it has none.

## Decisions

- There is no menu entry yet: the menu lists only screens that exist, and
  "Explore" there would open everything, which is not built.
- A next page replaces the drawing.
- Changing a filter goes back to the closest notes. The graph last read stays
  up while the next one is read, so the focus is not lost.
- Search only moves; it never hides. Enter again goes to the next match.
- "Show what AI found" is a later task.

## Tests

[ExploreScreen.test.tsx](ExploreScreen.test.tsx) covers the states and the
panel, search and filters. [explore.spec.ts](../../../e2e/explore.spec.ts) runs
GRPH-1, 2, 4, 5 and 6 against the backend.
