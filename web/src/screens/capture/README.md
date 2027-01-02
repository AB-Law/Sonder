# Quick capture

A box that saves a thought to the Inbox from any screen, after the
[design](../../../../docs/design/screens/inbox/inbox.html).

## The files

- [Capture.tsx](Capture.tsx): the box's state, and what opens it.
- [CaptureDialog.tsx](CaptureDialog.tsx): the box, and
  [ThoughtBox.tsx](ThoughtBox.tsx) its writing area.
- [LetterChoice.tsx](LetterChoice.tsx): turning the C key off.
- [CaptureNotice.tsx](CaptureNotice.tsx): the short message afterwards.
- [useCapture.ts](useCapture.ts): the words, saving and trying again.
- [captureApi.ts](captureApi.ts): the thought as a note, and the call.
- [useKeptThoughts.ts](useKeptThoughts.ts): sending what waited on this device.
- [shortcuts.ts](shortcuts.ts): C and Ctrl Shift Space (Cmd on a Mac).

## Rules that must stay true

1. Words are cleared only once the server has stored them, or this device has
   kept them to send.
2. The same words sent again keep their IDs, so they are stored once.
3. While words are unsaved, the browser asks before closing the window.

## Decisions

- [App.tsx](../../App.tsx) wraps every signed-in screen in it, and gives the
  [menu](../../menu/README.md) the way to open it.
- C does nothing while typing. It can be turned off in the box, as WCAG 2.1.4
  asks of a single-letter shortcut.
- If nothing answers, the thought is kept in the browser's storage, unencrypted
  like unsent notes, and sent when the connection or the server is back. A
  server that refuses it leaves the words in the box.

## Tests

[Capture.test.tsx](Capture.test.tsx) covers loading, empty and error states, and
[capture.spec.ts](../../../e2e/capture.spec.ts) covers INBX-1.
