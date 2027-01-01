# Map of a note

The note and the notes linked from or to it, as boxes joined by named arrows.
It follows the
[graph design](../../../../../docs/design/screens/graph/README.md). It shows in the
[writing screen's](../README.md) Map view, at a note's address plus `#map`, and
beside the text in Split, at `#split`.

## The files

- [NoteMap.tsx](NoteMap.tsx): reading it, with loading and failed, and again
  after each save of the text.
- [MapView.tsx](MapView.tsx): the map once read, as boxes or as a list.
- [links.ts](links.ts): a link either way, and where it came from.
- [Board.tsx](Board.tsx): arrows and their names; [Box.tsx](Box.tsx): one box.
  [lineEnds.ts](lineEnds.ts) stops an arrow at a box's edge.
- [LinkList.tsx](LinkList.tsx): every link, from and to this note.
- [LinkDetails.tsx](LinkDetails.tsx) with [usePicked.ts](usePicked.ts): who made
  a link and its sentence, renaming and removing it.
  [openSentence.ts](openSentence.ts) goes to the paragraph.
- [AddLink.tsx](AddLink.tsx) with [useAddLink.ts](useAddLink.ts): finding a note
  by name, or creating it, and linking it. It shares the
  [@ picker](../links.md)'s search.
- [layout.ts](layout.ts): where boxes go; [drag.ts](drag.ts): following a pointer.
- [usePlaces.ts](usePlaces.ts) with [positionSaver.ts](positionSaver.ts): moves.
- [useLinks.ts](useLinks.ts): link changes; [mapApi.ts](mapApi.ts): the calls.
- [linkKinds.ts](../../../shared/linkKinds.ts): the words for what a link can say.

## Rules that must stay true

1. Everything works from the keyboard. Arrow keys move the focused box.
2. A box has one save on its way at a time, so an old place never wins.
3. Every link can show its source sentence, or says why it has none.

## Decisions

- A box never moved sits on a ring around the middle, or one further out when
  there are many. Only moved boxes are saved.
- At most 50 linked notes get a box, moved ones first. The list has every link.
- An arrow's name is a button: it opens the same panel a row of the list does.
- A link made in the text is removed there, not here: the
  [text is the truth](../links.md), and it would be made again.
- A link AI made is a dashed line marked "AI", and is removed here.
- Links added here have no paragraph, so the text's syncing leaves them alone.
- The same note is not added twice with the same words.
- A deleted note keeps its box and link, so the link can be removed. The backend
  does not take a place for it.
- Related notes that link to this one are drawn too, so the map and Explore
  agree. The [Related panel](../related.md) says why.

## Tests

[NoteMap.test.tsx](NoteMap.test.tsx) covers loading, empty, error, moving,
adding, renaming and removing, and [sources.test.tsx](sources.test.tsx) both
directions, each kind of source and the limit.
[map.spec.ts](../../../../e2e/map.spec.ts) runs them against the backend,
with GRPH-2.
