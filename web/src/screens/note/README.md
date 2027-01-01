# Writing screen

One note: its title, text, labels, type and save state. It follows the
[writing design](../../../../docs/design/screens/writing/writing.html), with only
what works today.

## The files

- [NoteScreen.tsx](NoteScreen.tsx) with [useNote.ts](useNote.ts): reading it.
  [useFoundParagraph.ts](useFoundParagraph.ts) goes to the paragraph asked for, also in the open note.
- [NoteEditor.tsx](NoteEditor.tsx): the [TipTap](https://tiptap.dev/) editor.
- [DayEditor.tsx](DayEditor.tsx): the [daily page](../today/README.md)'s editor.
- [Labels and type](labels-and-type.md): the Details panel. [Who may read](who-may-read.md). [Found](found.md), [related](related.md), [your views](topic-views.md).
  [Write, Split and Map](views.md). [Status](NoteStatusRow.tsx) and
  [suggestion](../../shared/SpaceSuggestion.tsx) for spaces. [Contradictions](contradictions.md).
- [Map](map/README.md): what the note links to. [Links](links.md): the @ picker.
- [extensions.ts](extensions.ts): what a note may hold;
  [blocks.ts](blocks.ts) is check lists and tables, [images.md](images.md) pictures.
- [Toolbar.tsx](Toolbar.tsx): the formatting toolbar.
- [tools.tsx](tools.tsx): its buttons, [icons.tsx](icons.tsx) their drawings,
  [ToolbarSelect.tsx](ToolbarSelect.tsx) its lists.
- [paragraphStyle.ts](paragraphStyle.ts): text, title, headings and quote.
  [textMarks.ts](textMarks.ts) is font and size for chosen words.
- [noteSaver.ts](noteSaver.ts): when to save ([doc.ts](doc.ts)); [noteApi.ts](noteApi.ts).
- [SaveStatus.tsx](SaveStatus.tsx): "Saved". [Deleting](deleting.md) a note.
  [Offline](offline.md) writing. [History](../history/README.md).

## Rules that must stay true

1. Every paragraph and heading keeps a UUID in `attrs.id`.
2. A save with no answer is sent again unchanged, before anything newer. A new
   one would look like a conflict if the first had in fact arrived.
3. A note the editor cannot show in full is never opened, so never overwritten.

## Decisions

- A save goes 800 ms after typing stops, and at least every 5 seconds while it
  does not.
- A new note is stored at its first written character.
- The editor is downloaded when first needed. The first heading is the title.
- Font and size apply to the chosen words, not the whole note, and are stored
  as names, not CSS. Pasted text cannot bring other fonts or sizes.
- A choice made by keyboard in a toolbar list keeps the focus there, so the
  arrows can step through it (WCAG 3.2.2).
- "Tick item" and Ctrl Enter tick a box, because Tab indents and never reaches it.
- A new table is two by two with a header row, for screen readers. Its row and
  column buttons show only inside it, and it cannot hold another table.
- Escape leaves the text for the toolbar, because Tab indents lists. Escape
  there goes back.

## Tests

[NoteScreen.test.tsx](NoteScreen.test.tsx) covers loading, empty and error
states, [Toolbar.test.tsx](Toolbar.test.tsx) covers each toolbar action,
[blocks.test.tsx](blocks.test.tsx) covers lists, tables and their paragraph IDs,
[noteSaver.test.ts](noteSaver.test.ts) covers saving,
[write.spec.ts](../../../e2e/write.spec.ts) covers SAVE-1 and SAVE-5, and
[format.spec.ts](../../../e2e/format.spec.ts) checks that styles survive a
reload and work by keyboard, as
[blocks.spec.ts](../../../e2e/blocks.spec.ts) does for ticks and tables.
