# Write, Split and Map

A note is shown as its text, its [map](map/README.md), or both side by side.

## The files

- [NoteHead.tsx](NoteHead.tsx): the bar above the note.
- [ViewSwitch.tsx](ViewSwitch.tsx): the three buttons.
- [useView.ts](useView.ts): the view in use, sending unsaved text before the map
  reads it, and counting saves so that the map beside the text is read again.
- [The address](../../shared/viewAddress.ts): nothing, `#split` or `#map`.

## Rules that must stay true

1. Changing the view hides the editor and never removes it, so unsaved text,
   the cursor and undo stay.

## Decisions

- Each change of view is a step in the browser's history, so Back returns.
- Under 720px there is no Split, and `#split` shows writing.
- Choosing Split closes Details, to give both halves the width.

## Tests

[views.test.tsx](views.test.tsx) covers switching, and the map's loading, empty
and error states. [views.spec.ts](../../../e2e/views.spec.ts) checks it by
keyboard in a browser.
