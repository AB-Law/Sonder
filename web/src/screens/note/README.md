# Writing screen

One note: its title, its text and whether it is saved. It follows the
[writing design](../../../../docs/design/screens/writing/writing.html), with only
what works today.

## The files

- [NoteScreen.tsx](NoteScreen.tsx): loading, not found and failed.
- [useNote.ts](useNote.ts): reads the note.
- [NoteEditor.tsx](NoteEditor.tsx): the [TipTap](https://tiptap.dev/) editor.
- [extensions.ts](extensions.ts): what a note may hold.
- [Toolbar.tsx](Toolbar.tsx): paragraph style and lists.
- [noteSaver.ts](noteSaver.ts): when to save, and trying again.
- [noteApi.ts](noteApi.ts): the note calls, as named outcomes.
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
- From the design, still to come: the side menu, topics and labels, Split and
  Map, the Details panel, and other formatting.
- Escape leaves the text for the toolbar, because Tab indents lists.

## Tests

[NoteScreen.test.tsx](NoteScreen.test.tsx) covers loading, empty and error
states, [noteSaver.test.ts](noteSaver.test.ts) covers saving, and
[write.spec.ts](../../../e2e/write.spec.ts) covers SAVE-1 and SAVE-5.
