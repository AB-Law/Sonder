# Labels, type and space

Part of the [writing screen](README.md).

## The files

- [NoteLabels.tsx](NoteLabels.tsx): topics and #labels above the title, with
  [useNoteGroups.ts](useNoteGroups.ts).
- [NoteDetails.tsx](NoteDetails.tsx): the Details panel, with
  [useDetailsPanel.ts](useDetailsPanel.ts) for when it is open.
  [DetailsBody.tsx](DetailsBody.tsx) picks the type and
  [FieldInput.tsx](FieldInput.tsx) fills a field, with
  [useNoteDetails.ts](useNoteDetails.ts) and [detailsApi.ts](detailsApi.ts).
- [NoteSpaces.tsx](NoteSpaces.tsx): the note's spaces, with
  [useNoteSpaces.ts](useNoteSpaces.ts).
- [useStored.ts](useStored.ts): whether the server has the note yet.

## Decisions

- A topic is a collection and a #label is a tag. A topic has its own remove
  button, which the design lacks, or there would be no way to take one off.
- Both appear once the note is stored, as the API needs its ID.
- A text, number or date field is saved on leaving it or on Enter.
- Wider than 1000px the Details panel sits beside the text, and each note opens
  with it, except in Split. Narrower, it covers the text, so it starts closed,
  takes the focus when opened and closes when the focus leaves it.
- A space is added with a button, not by choosing it, so that stepping through
  the list by keyboard adds nothing (WCAG 3.2.2). Moving into a separate space
  asks first. A journal page has no space row, and suggestions wait for AI.
- Ctrl or Cmd and `\` opens and closes it. Escape closes it only from inside it
  or from its button, because Escape in the text goes to the toolbar.

## Tests

[NoteLabels.test.tsx](NoteLabels.test.tsx) and
[NoteDetails.test.tsx](NoteDetails.test.tsx) and
[NoteSpaces.test.tsx](NoteSpaces.test.tsx) cover loading, empty and error
states, and [library.spec.ts](../../../e2e/library.spec.ts) covers both end to
end.
