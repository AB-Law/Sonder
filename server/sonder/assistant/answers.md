# Answers with quotes

Part of the [assistant](README.md). A question is answered with points, each one
shown by your own words. Nothing is written to any note.

## The endpoints

For the chat screen. Types are in [answer_schemas.py](answer_schemas.py) and
[answering_models_service.py](answering_models_service.py), and in the generated
web client under the `assistant` tag.

| Call | Does |
| --- | --- |
| `GET /assistant/models` | The model on this computer, the cloud one, and which is the default. Show it before sending |
| `POST /assistant/ask` | `Asked` in, `Reply` out |

`Asked` has `question`, `place` (`local` or `cloud`), `world_id` (real life if
left out; a separate space's ID otherwise) and `follows`.

`Reply.outcome` is `answered`, `found_nothing` or `cannot_answer_fully`. Each
point has `says` (the AI's words), `quote` (yours), `note_id` and `paragraph_id`
to open, `note_name`, `journal_day` (journal pages only), `edited_at` and
`private`. `left_out` counts private paragraphs not sent to the cloud.

**Follow-ups:** send the last `turn_id` as `follows`. A reply without one (nothing
found) does not replace it. Changing the world means leaving `follows` out.

A refusal is HTTP 409 with `detail` and a `reason`:

| `reason` | Meaning |
| --- | --- |
| `new_conversation` | The earlier turns cannot be used: forgotten, another world, or a paragraph is gone or now "no AI" |
| `private_earlier` | Earlier answers used private notes, so the cloud cannot continue |
| `no_model` | That model is off, or has no key |
| `cap_reached` | The month's cloud limit |
| `failed` | The model did not give a usable answer |

## How an answer is made

1. A question that needs every note is turned away
   ([broad_questions.py](broad_questions.py)).
2. [Search finds paragraphs](../search/questions.md) in the one world. A
   follow-up also searches with the question before it.
3. For the cloud, private paragraphs are dropped and counted.
4. The [gateway asks the model](../ai_gateway/questions.md) for points in
   [this shape](answer_shape.py).
5. [Quotes are checked](quote_check.py) and points that fail are
   [dropped](answer_points.py). None left: "found nothing".

## Rules that must stay true

1. A shown quote is cut from the paragraph, never taken from the model.
2. One world for the whole conversation. A note moved since it was quoted ends
   the conversation.
3. Private text never goes to the cloud, in a new paragraph or an earlier turn.
4. The browser gets only a turn's ID, so it cannot say what an answer was made
   from ([conversations.py](conversations.py)).
5. It reads and never writes. Questions and answers are not saved or logged.

## Decisions

- The place is always sent by the caller, so nothing goes to the cloud unseen.
- Conversations are held in memory: 200 answers at most, gone on restart.
- The last 3 turns are sent to the model, to leave room for the paragraphs. The
  privacy of older ones still counts.
- A quote needs two words, unless it is the whole paragraph. Case, spacing and
  the kind of quotation mark may differ.
- A wrong paragraph number is forgiven if the quote is in another one sent.
- The AI's own sentence is dropped, with its point, if it puts words in double
  quotation marks that are in no paragraph.
- The AI's sentence is otherwise not checked against its quote.
- Questions that need every note are spotted by wording (English only) and by the
  model itself.

## Tests

[test_answers.py](../../tests/assistant/test_answers.py) covers ASST-3, PRIV-6,
ASST-10 and ASST-16; [test_quote_check.py](../../tests/assistant/test_quote_check.py)
ASST-9; [test_assistant.py](../../tests/api/test_assistant.py) the endpoints.
ASST-1, ASST-2 and ASST-13 are scores: `make eval MODEL=assistant`.
