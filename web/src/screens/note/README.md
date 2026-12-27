# Writing screen

One note: its title, text, labels, type and save state. It follows the
[writing design](../../../../docs/design/screens/writing/writing.html), with only
what works today.

## The files

- [NoteScreen.tsx](NoteScreen.tsx): loading, not found and failed.
- [useNote.ts](useNote.ts) reads it; [useFoundParagraph.ts](useFoundParagraph.ts)
  goes to the paragraph in the address and marks it until the note changes.
- [NoteEditor.tsx](NoteEditor.tsx): the [TipTap](https://tiptap.dev/) editor.
- [Labels and type](labels-and-type.md): topics, #labels and the Details panel.
- [extensions.ts](extensions.ts): what a note may hold;
  [blocks.ts](blocks.ts) is check lists and tables, [images.md](images.md) pictures.
- [Toolbar.tsx](Toolbar.tsx): the formatting toolbar.
- [tools.tsx](tools.tsx): its buttons, [icons.tsx](icons.tsx) their drawings and
  [ToolbarSelect.tsx](ToolbarSelect.tsx) its drop-down lists.
- [paragraphStyle.ts](paragraphStyle.ts): text, title, headings and quote.
  [textMarks.ts](textMarks.ts) is font and size for chosen words.
- [noteSaver.ts](noteSaver.ts): when to save; [noteApi.ts](noteApi.ts): the calls.
- [SaveStatus.tsx](SaveStatus.tsx): "Saved", and what went wrong.

## Rules that must stay true

1. Every paragraph and heading keeps a UUID in `attrs.id`.
2. A save with no answer is sent again unchanged, before anything newer. A new
   one would look like a conflict if the first had in fact arrived.
3. A note the editor cannot show in full is never opened, so never overwritten.

## Decisions

- A save goes 800 ms after typing stops, and at least every 5 seconds while it
  does not.
- A new note is stored at its first written character.
- The editor is downloaded when a note is first opened, not with the app.
- The title is the first heading of the document. The API has no title field.
- The text is kept only while the page is open. Keeping it on the device is
  [offline saving](https://github.com/AB-Law/Sonder/issues/11).
- Font and size apply to the chosen words, not the whole note, and are stored
  as names, not CSS. Pasted text cannot bring other fonts or sizes.
- A choice made by keyboard in a toolbar list keeps the focus there, so the
  arrows can step through it (WCAG 3.2.2).
- Still to come from the design: the side menu, topics, labels, Split, Map,
  and the Details panel.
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
