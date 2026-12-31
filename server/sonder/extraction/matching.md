# Matching names

Part of the [extraction module](README.md). It says which of your notes and
found items the names in a [reading](reading.md) mean.

## Public functions

| Function | Does |
| --- | --- |
| `NameMatcher(database, gateway).match(owner, Findings)` | `Matches`: findings ready to store, suggestions included |

Matching stores nothing: [linking.py](linking.py) does. It raises
`NoteNotFoundError` or a `GatewayError`.

## The files

- [matcher.py](matcher.py): the rules for what is sure.
- [candidates.py](candidates.py): what a name could mean.
- [name_rules.py](name_rules.py): when two names are alike, with no database.
- [comparing.py](comparing.py): asking the model.
- [match_answers.py](match_answers.py): the shape it answers in: a verdict and
  a short reason for each paragraph. The reason is shown with a question.
- [matches.py](matches.py): what comes out.

## Rules that must stay true

1. Only things in the note's own world are offered, and only the owner's.
2. It never joins two things that already exist.
3. AI makes no note.
4. All candidates for a name are compared in one request, so one private
   paragraph keeps the whole comparison on your computer.
5. Only paragraphs are sent to a model. No name goes in the answer shape.

## Decisions

- **Sure** means the same name, and the model says it is the same from what the
  paragraphs say. A found name is then given that item, or linked to that note.
- **Only one of that name**: a found item is also given the one known item of
  its name if the model was asked and did not say it is different. Waiting for
  proof left 1 in 5 repeats joined on made-up notes, and one person as 32. Going
  by the name joined 96%, with two people wrongly made one, so the model is
  still asked. A note is never linked this way.
- Otherwise **unsure** becomes a suggestion, as does part of a name ("Ada", "Ada Okafor")
  and two sure answers of one sort. **Different** is dropped.
- A first line of more than four words is a sentence, so only the same words
  match it.
- A paragraph that shows two candidates, such as a note and an item in it, is
  sent once, and its verdict counts for both.
- A note is shown to the model by its first two paragraphs with words, and an
  item by its most private mention that AI may read. If that is the note's name
  line, the next paragraph goes with it.
- If AI may not read a candidate, or more than five share a name, no model is
  asked and all are suggestions. With more than five, those that share only
  part of the name are left out first.
- An item the note already has stays. A link it already has stays without asking.
  A removed link and a rejected item are not asked about again.
- A link says what the note's text said, if the note is named after its source,
  such as "Priya" causes "ambition". Otherwise it is "relates to".
- A link the text gives between two other things is not stored: a note's
  findings hold links from that note only.
- Suggestions are stored with the findings, and answered in
  [merging](../graph/merging.md). A merged item is matched by any of its names.

## Tests

[test_matcher.py](../../tests/extraction/test_matcher.py) covers PRIV-3, two
people with one name, worlds and two accounts, and
[test_name_rules.py](../../tests/extraction/test_name_rules.py) the names.
