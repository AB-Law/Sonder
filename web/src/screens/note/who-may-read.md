# Who may read a note

Part of the [writing screen](README.md). The "Who may read it" row in Details,
after the [design](../../../../docs/design/screens/ai/privacy.html). The rules
are on the [server](../../../../server/sonder/notes/privacy.md).

## The files

- [Reader.tsx](Reader.tsx): the level, why, the paragraphs held back and
  "Change", with [usePrivacy.ts](usePrivacy.ts) and
  [privacyApi.ts](privacyApi.ts).
- [PrivacyDialogs.tsx](PrivacyDialogs.tsx): the three choices and the warning.
- [DayAbout.tsx](DayAbout.tsx): the line under a daily page's date, told of a
  change by [privacyChanges.ts](privacyChanges.ts).
- [privacyWords.ts](privacyWords.ts): the words, and what a choice sends.
- [showParagraph.ts](showParagraph.ts): "Show it" asks the editor for a paragraph.

## Rules that must stay true

1. Allowing the cloud always asks first, and the safe button has the focus.
2. A level is shown only once the server has said it.
3. Choosing for an Inbox thought is stored, even when it is the usual level, so
   sorting it cannot open it to the cloud again.

## Decisions

- Choosing the usual level of a note or journal page stores nothing.
- The design's notices about AI being off, at its limit or not set up wait for
  the AI settings, and so does "jobs waiting for the cloud are cancelled": no job
  reads a note yet.

## Tests

[Reader.test.tsx](Reader.test.tsx) covers the choices, the warning and failures,
and [DayAbout.test.tsx](DayAbout.test.tsx) the daily page's line, and
[privacy.spec.ts](../../../e2e/privacy.spec.ts) allows and withdraws the
cloud by keyboard, on a note and on a day.
