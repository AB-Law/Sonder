# Explore

Two screens of the [shared graph](../../shared/graph/README.md), after the
[graph design](../../../../docs/design/screens/graph/README.md):

- The graph of everything, at `/#explore`, from the menu's "Explore": your notes
  in groups, one of which can be open. From
  [GET /graph/clusters](../../../../server/sonder/graph/clusters.md).
- The graph around one note, at `/#explore/<id>`, from the note screen's
  "Explore" button. From
  [GET /notes/{id}/near](../../../../server/sonder/graph/near.md).

## The files

- [ExploreScreen.tsx](ExploreScreen.tsx): loading, failed, not there and empty.
- [Explorer.tsx](Explorer.tsx): the heading and "the next ones".
- [exploreApi.ts](exploreApi.ts): the calls.
- [everything](everything): the graph of everything.
  [EverythingScreen.tsx](everything/EverythingScreen.tsx),
  [useEverything.ts](everything/useEverything.ts) (filters, pages and the open
  group), [everythingApi.ts](everything/everythingApi.ts) and
  [EverythingPages.tsx](everything/EverythingPages.tsx).

## Rules that must stay true

The [shared graph](../../shared/graph/README.md) holds them.

## Decisions

- Choosing a group opens it at once. Only one is open at a time: opening another
  closes it. Which one was open is not saved.
- Opening moves the focus to the group's best note, and closing moves it back to
  the group.
- The links between two dots, one of them a group, are one line with a count.
- A next page replaces the drawing.
- "Show what AI found" is a later task.

## Tests

[ExploreScreen.test.tsx](ExploreScreen.test.tsx) covers the states and the
panel, search and filters. [explore.spec.ts](../../../e2e/explore.spec.ts) runs
GRPH-1, 2, 4, 5 and 6 against the backend.
[EverythingScreen.test.tsx](everything/EverythingScreen.test.tsx) and
[everything.spec.ts](../../../e2e/everything.spec.ts) cover the graph of
everything, with GRPH-1 at 5,000 notes.
