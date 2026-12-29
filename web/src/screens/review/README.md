# Review

The review queue (`/#review`): AI asks before it joins two things, one question
at a time, after the
[design](../../../../docs/design/screens/ai/review.html).

## The files

- [ReviewScreen.tsx](ReviewScreen.tsx): the two tabs and "Merge two yourself".
- [ToDecide.tsx](ToDecide.tsx) and [QuestionCard.tsx](QuestionCard.tsx): the
  question in front and its answers.
- [NameDialog.tsx](NameDialog.tsx), [NoteDialog.tsx](NoteDialog.tsx) and
  [MergeDialog.tsx](MergeDialog.tsx): the forms.
- [DecidedList.tsx](DecidedList.tsx): past answers and the way back.
- [useReview.ts](useReview.ts) and [useKeys.ts](useKeys.ts): working through the
  queue, and the keys.
- [reviewApi.ts](reviewApi.ts) and [words.ts](words.ts): the calls and wording.

## Rules that must stay true

1. Nothing changes until you answer.
2. A, R, E and U do nothing while you type, choose or have a form open.

## Decisions

- "Skip for now" moves a question to the back on this screen only.
- Undo covers the answers given since the screen opened. Older ones are under
  Decided.
- Unlike the design, a card gives no reason for the question: none is stored.

## Tests

[ReviewScreen.test.tsx](ReviewScreen.test.tsx), and
[review.spec.ts](../../../e2e/review.spec.ts) in a browser.
