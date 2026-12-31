# Questions

Part of the [AI gateway](README.md). One checked, recorded call that answers a
typed question from paragraphs.

## Using it

Call `AiGateway.ask_question(owner, QuestionRequest, shape)`. The types are in
[question_service.py](question_service.py).

A request holds the task name, the question, paragraph IDs, the place (local or
cloud) and the earlier turns. The reply, `Answered`, holds the answer, the place,
the model and `built_from`: every paragraph behind the answer. Keep it, and pass
it back as that turn's `built_from`.

## Rules that must stay true

1. The place asked for is the only one used. There is no fallback either way.
2. Cloud is refused with `PrivateTextError` if any paragraph, or any paragraph
   behind an earlier answer, is private now.
3. "No AI" text, new or behind an earlier answer, goes to no model.
4. The question and answers are never recorded, logged or put in an error.
5. The [monthly cap](spending.md) applies: a cloud question it has no room for
   raises `CapReachedError`.

## Decisions

- Earlier paragraphs are looked up only for their privacy. Their words are not
  sent again.
- `built_from` includes the earlier turns', so a caller that drops old turns
  cannot make a later answer look public.
- If an earlier paragraph has since been removed, its privacy cannot be told, so
  the follow-up raises `UnreadablePassageError`. Start a new conversation.
- The typed question itself goes where the person chose to send it.
- The gateway trusts the caller's `built_from`. A caller must take it from its
  own replies, not from text a note or a model wrote.

## Tests

[test_questions.py](../../tests/ai_gateway/test_questions.py) is ASST-6 to
ASST-8.
