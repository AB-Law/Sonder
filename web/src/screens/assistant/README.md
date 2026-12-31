# Assistant screen

Asks a question about what you wrote, at `#assistant`. It follows the
[assistant design](../../../../docs/design/screens/assistant/assistant.html).
What the server does is in
[answers.md](../../../../server/sonder/assistant/answers.md).

## The files

- [AssistantScreen.tsx](AssistantScreen.tsx): the page.
- [conversation.ts](conversation.ts): what is on screen, held in memory.
- [asking.ts](asking.ts): sending, stopping and asking again.
- [answerers.ts](answerers.ts): who can answer, and the words that say so.
- [AskForm.tsx](AskForm.tsx), [WorldPicker.tsx](WorldPicker.tsx),
  [Banners.tsx](Banners.tsx) and [Start.tsx](Start.tsx): around the answers.
- [Talk.tsx](Talk.tsx) and [OutcomeView.tsx](OutcomeView.tsx): each question,
  with [Refused.tsx](Refused.tsx), [Answer.tsx](Answer.tsx) and
  [Quote.tsx](Quote.tsx).
- [BackToAnswer.tsx](BackToAnswer.tsx): shown above a note opened from a quote.

## Rules that must stay true

1. A question never goes in an address or in the browser's storage.
2. Nothing is kept after the page is closed or you sign out.
3. Choosing another world clears the conversation, and no `follows` is sent.
4. Who will answer, and what leaves this computer, shows before sending.

## Decisions

- Enter asks, and Shift with Enter starts a new line.
- An example question fills the box. It is not sent until you press Ask.
- The conversation stays while you use other screens, so a quote can be opened
  and the answer read again.
- Stop gives up waiting. The model may still finish, but its answer is dropped.

## Tests

[AssistantScreen.test.tsx](AssistantScreen.test.tsx) covers the states, and
[assistant.spec.ts](../../../e2e/assistant.spec.ts) ASST-11, ASST-12, ASST-17
and the keyboard.
