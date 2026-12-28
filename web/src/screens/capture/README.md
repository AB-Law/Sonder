# Quick capture

A box that saves a thought to the Inbox from any screen, after the
[design](../../../../docs/design/screens/inbox/inbox.html).

## The files

- [Capture.tsx](Capture.tsx): the button, and what it shows.
- [CaptureDialog.tsx](CaptureDialog.tsx): the box, and
  [ThoughtBox.tsx](ThoughtBox.tsx) its writing area.
- [LetterChoice.tsx](LetterChoice.tsx): turning the C key off.
- [CaptureNotice.tsx](CaptureNotice.tsx): the short message afterwards.
- [useCapture.ts](useCapture.ts): the words, saving and trying again.
- [captureApi.ts](captureApi.ts): the thought as a note, and the call.
- [shortcuts.ts](shortcuts.ts): C and Ctrl Shift Space (Cmd on a Mac).

## Rules that must stay true

1. Words are cleared only once the server has stored them.
2. The same words sent again keep their IDs, so they are stored once.

## Decisions

- [App.tsx](../../App.tsx) adds it beside every signed-in screen.
- C does nothing while typing. It can be turned off in the box, as WCAG 2.1.4
  asks of a single-letter shortcut.
- The button floats until the side menu exists, which is where the design has it.
- Unsent words are kept only while the page is open. Keeping them on the device
  is [offline saving](https://github.com/AB-Law/Sonder/issues/11).

## Tests

[Capture.test.tsx](Capture.test.tsx) covers loading, empty and error states, and
[capture.spec.ts](../../../e2e/capture.spec.ts) covers INBX-1.
