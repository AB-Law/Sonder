# Links in the text

Part of the [writing screen](README.md), and of the daily page's editor. Typing
@ links another note, following the
[links design](../../../../docs/design/screens/links/links.html). A web address
typed or pasted is a link too: see [web links](web-links.md).

## The files

- [LinkPicker.tsx](LinkPicker.tsx): the list under the @.
  [useLinkPicker.ts](useLinkPicker.ts) holds its state,
  [usePickerKeys.ts](usePickerKeys.ts) its keys,
  [useTargets.ts](useTargets.ts) and [linkChoices.ts](linkChoices.ts) its rows,
  [ChoiceLabel.tsx](ChoiceLabel.tsx) what each says. 
  [ChoiceList.tsx](ChoiceList.tsx) draws the rows, here and on the map.
- [linkQuery.ts](linkQuery.ts): what counts as asking for a link.
- [noteLink.ts](noteLink.ts) and [NoteLinkView.tsx](NoteLinkView.tsx): the link
  in the text. [linkNames.ts](linkNames.ts) holds current names.
- [linkSync.ts](linkSync.ts) with [linkMentions.ts](linkMentions.ts): the stored
  links. [linkApi.ts](linkApi.ts): finding and creating notes.

## Linked here

The Details panel lists the notes that link to this one, each with the sentence
around the link. Choosing one opens it at that paragraph.

Each entry also says how long ago its note was edited. A journal page says
"Journal" instead, as in the design: its name is already its day.

- [Backlinks.tsx](Backlinks.tsx): the list, read by
  [backlinkApi.ts](backlinkApi.ts) each time the panel opens.
- [linkedSentence.ts](../../shared/linkedSentence.ts): picks the sentence by this note's name.
  A link made under an earlier name shows its whole paragraph.
- A link made on a map has no sentence, and the list says so.
- A link AI made is marked, and [can be removed](found.md) from here.
- Each note is listed once, however many links it has here.
- Still to come from the design: "Journal" and how long ago, which need the API
  to say more about each source.

Tests: [Backlinks.test.tsx](Backlinks.test.tsx) covers loading, empty and error
states, and [linkedSentence.test.ts](../../shared/linkedSentence.test.ts) the sentence.

## Rules that must stay true

1. A link holds the note's ID. Its name is only what to show until the current
   one is read, and what search finds.
2. A stored link is made from text the server already has, never before.
3. Links with no paragraph were not made in the text, so syncing leaves them.
4. Only notes the Library lists are offered. A journal or Inbox name must not be
   copied into a note that may be sent to a cloud AI.

## Decisions

- One stored link for each note the text links to, however often. It is checked
  against the text after each save and on opening, so undo, cutting and a save
  made while offline all come right without their own handling.
- If its paragraph no longer holds the link, it is made again from one that
  does, keeping what it says.
- Search and the Library read the name the link was made with. A rename shows in
  the link at once, and reaches search when the link is made again.
- Names are found by any part of them, with a POST so they are not logged.
- A new note from the picker holds only its title. In a separate space it is
  put in that space. Should that fail, the note is left in real life.
- Only notes of the open note's world are offered. From a separate space, real
  life notes follow as "Based on", and the server stores such a link as
  "based on". The map's "Add a note" does the same, whatever kind is chosen.
- Alt and Enter open the link beside the cursor, as a link inside editable text
  cannot take the focus.

## Tests

[LinkPicker.test.tsx](LinkPicker.test.tsx) covers the picker and its loading,
empty and error states, [linkSync.test.ts](linkSync.test.ts) the stored links,
and [links.spec.ts](../../../e2e/links.spec.ts) that a link made with @ is in the
target's backlinks.
