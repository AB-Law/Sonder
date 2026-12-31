# A graph

The drawing and the list of notes and links, after the
[graph design](../../../../docs/design/screens/graph/README.md). The
[explore screens](../../screens/explore/README.md) and a
[space's graph](../../screens/spaces/README.md) use them.

## The files

- [model.ts](model.ts): what is drawn and listed.
- [GraphView.tsx](GraphView.tsx): a graph's whole screen below its heading: the
  bar, the drawing or list, the key and the chosen note or link
  ([PickedPanel.tsx](PickedPanel.tsx) with [usePicked.ts](usePicked.ts)). A
  screen gives it the notes, links and its own search.
- [useFind.ts](useFind.ts): search by name. A match on another page opens it.
- [useFinds.ts](useFinds.ts) with [finds.ts](finds.ts): "Show what AI found",
  from [POST /graph/finds](../../../../server/sonder/graph/finds.md), with
  [found.css](found.css).
- [useAsked.ts](useAsked.ts): pages and filters. [reading.ts](reading.ts): the
  types, tags and links every graph reads.
- [GraphBoard.tsx](GraphBoard.tsx): the drawing. [drawing.ts](drawing.ts) draws
  the lines, zoom and panning with [Cytoscape.js](https://js.cytoscape.org) (MIT),
  and [useDrawing.ts](useDrawing.ts) keeps it to the screen and the theme.
- [places.ts](places.ts): where notes go; [arrows.ts](arrows.ts): arrow keys.
- [GraphList.tsx](GraphList.tsx) and [GraphKey.tsx](GraphKey.tsx).
- [GraphBar.tsx](GraphBar.tsx): the search box, the filters, zoom and "List",
  with [filters.ts](filters.ts): what is chosen, what the server is asked for
  and which drawn notes match a name. The server narrows the graph before
  choosing its 500 ([near.md](../../../../server/sonder/graph/near.md)).
- [DotMark.tsx](DotMark.tsx): a note's type mark, or a group's count.
- [typeMarks.ts](typeMarks.ts) and [TypeMark.tsx](TypeMark.tsx): the mark of a
  type. It needs nothing else here, so other screens can use it.

## Rules that must stay true

1. Types differ by letters, and AI's links by a dashed line and "AI", never by
   colour alone.
2. The list has every note and link the drawing has.
3. Nothing is animated, and where dots are is not saved.
4. No more than 500 dots are drawn, and every link between two notes shows its
   source sentence, or says why it has none.

## Decisions

- "Show what AI found" is off whenever a graph opens. Finds are dashed hollow
  marks with "AI", joined to their notes by "mentioned in". They are drawn
  after the notes, up to 500 dots, and a type, tag or "Mine" filter hides them.
- Changing a filter goes back to the first page. The graph last read stays up
  while the next one is read, so the focus is not lost.
- Search only moves; it never hides. Enter again goes to the next match.
- Dots and words are real buttons over the canvas, so keyboard and screen
  readers reach them; a canvas alone has nothing to focus.
- Names and words keep their size when the drawing shrinks. On a crowded graph
  zoomed out, only the 30 best notes are named, and very far out only the middle
  one and whatever is pointed at or chosen.
- A type's letters are given in the order of the account's types, which is by
  name. So a new type whose name sorts earlier can take an older one's letters.
  Keeping them would need each type's letters stored.
