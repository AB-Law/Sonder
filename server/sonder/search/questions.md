# Paragraphs for a question

Part of [search](README.md). It finds what an answer can be written from. No
model is asked to answer here.

`QuestionPassages(database, models).find(owner, Question(words, world_id))` in
[question_service.py](question_service.py) returns paragraphs, best first, each
with its note's ID and name, its own ID, its words and its
[privacy level](../notes/privacy.md). `meaning` is `used`, or `unavailable` when
the local model is off and only words were looked for.

## How they are picked

1. Paragraphs holding any of the question's main words
   ([main_words.py](main_words.py)), those with more of them first.
2. Paragraphs close in meaning, by the same rule as
   [search by meaning](by-meaning.md).
3. The two lists are merged: high in either, or found by both, comes first.
4. What fits the local model is kept ([context_limit.py](context_limit.py)).

The notes are read by
[notes/question_reading_service.py](../notes/question_reading_service.py).

## Rules that must stay true

1. Only the owner's paragraphs are returned.
2. One world only: real life, unless one separate space is named.
3. No removed paragraph, deleted note or "no AI" paragraph is returned.
4. A note's name is one of its paragraphs. A "no AI" name is left empty, and a
   private one makes every paragraph returned with it private.
5. The question is not logged. It goes to a company for search only if it is
   asked of the cloud and a [cloud search model](../ai_gateway/cloud-search.md)
   was picked.

## Decisions

- At most 40 paragraphs and about 9,000 tokens, of the 16,384 the local model
  reads. The size is estimated, with no tokenizer. A paragraph too big to fit is
  left out, never cut.
- The words that only shape a question ("what", "have", "written") are known for
  English only. In other languages every word counts.
- Words are whole words, so a language written without spaces is found by
  meaning, not by words.
- How close counts as close (0.45) was measured for typed search words. It has
  not been tried on whole questions with the real model.
- There is no index. With 5,000 notes it takes under a second, without the
  model's time.

## Tests

[test_questions.py](../../tests/search/test_questions.py) covers ASST-4, ASST-5,
ASST-15 and privacy, with a pretend model;
[test_question_speed.py](../../tests/search/test_question_speed.py) the speed,
and [test_question_words.py](../../tests/search/test_question_words.py) the main
words and the size limit.
