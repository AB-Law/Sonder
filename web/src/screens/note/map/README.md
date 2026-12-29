# Map of a note

The note and what it links to, as boxes with named lines. It follows the
[writing design](../../../../../docs/design/screens/writing/writing.html). It shows in the
[writing screen's](../README.md) Map view, at a note's address plus `#map`, and
beside the text in Split, at `#split`.

## The files

- [NoteMap.tsx](NoteMap.tsx): reading it, with loading and failed, and again
  after each save of the text.
- [MapView.tsx](MapView.tsx): the map once read, as boxes or as a list.
- [Board.tsx](Board.tsx): lines and their names; [Box.tsx](Box.tsx): one box.
- [LinkRow.tsx](LinkRow.tsx): renaming and removing one link.
- [AddLink.tsx](AddLink.tsx) with [useAddLink.ts](useAddLink.ts): finding a note
  by name, or creating it, and linking it. It shares the
  [@ picker](../links.md)'s search.
- [layout.ts](layout.ts): where boxes go; [drag.ts](drag.ts): following a pointer.
- [usePlaces.ts](usePlaces.ts) with [positionSaver.ts](positionSaver.ts): moves.
- [useLinks.ts](useLinks.ts): link changes; [mapApi.ts](mapApi.ts): the calls.
- [kinds.ts](kinds.ts): the words for what a link can say.

## Rules that must stay true

1. Everything works from the keyboard. Arrow keys move the focused box.
2. A box has one save on its way at a time, so an old place never wins.

## Decisions

- A box never moved sits on a ring around the middle. Only moved boxes are saved.
- A line's name is a button: it opens the same row the list shows.
- A link made in the text is removed there, not here: the
  [text is the truth](../links.md), and it would be made again.
- A link AI found is a dashed line marked "AI", and is removed here.
- Links added here have no paragraph, so the text's syncing leaves them alone.
- The same note is not added twice with the same words.
- A deleted note keeps its box and link, so the link can be removed. The backend
  does not take a place for it.

## Tests

[NoteMap.test.tsx](NoteMap.test.tsx) covers loading, empty, error, moving,
adding, renaming and removing. [map.spec.ts](../../../../e2e/map.spec.ts) runs it against
the backend.
