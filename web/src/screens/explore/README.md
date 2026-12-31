# Explore

The graph around one note, at `/#explore/<id>`, after the
[graph design](../../../../docs/design/screens/graph/README.md). The note screen's
"Explore" button leads here. It is a screen of the
[shared graph](../../shared/graph/README.md), from
[GET /notes/{id}/near](../../../../server/sonder/graph/near.md).

## The files

- [ExploreScreen.tsx](ExploreScreen.tsx): loading, failed, not there and empty.
- [Explorer.tsx](Explorer.tsx): the heading and "the next ones".
- [exploreApi.ts](exploreApi.ts): the calls.

## Rules that must stay true

The [shared graph](../../shared/graph/README.md) holds them.

## Decisions

- There is no menu entry yet: the menu lists only screens that exist, and
  "Explore" there would open everything, which is not built.
- A next page replaces the drawing.
- "Show what AI found" is a later task.

## Tests

[ExploreScreen.test.tsx](ExploreScreen.test.tsx) covers the states and the
panel, search and filters. [explore.spec.ts](../../../e2e/explore.spec.ts) runs
GRPH-1, 2, 4, 5 and 6 against the backend.
