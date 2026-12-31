# AI scoring

A test report for AI: what a model found, missed, got wrong and wrongly merged.
```sh
make eval MODEL=perfect          # a pretend model
make eval ANSWERS=answers.json   # score a file of answers
make db && make eval MODEL=local # your own model
make db && make eval MODEL=search # score search by meaning
make eval MODEL=assistant        # answers with quotes, after make db
make db && cd server && uv run python -m evals.connections # the "Me" page
```
`MODEL=local` has [extraction](../sonder/extraction/README.md) read the notes in
a throwaway database, with [the local model](../sonder/ai_gateway/local-model.md).
It also scores [related notes](../sonder/extraction/relating.md), with `bge-m3`.
`MODEL=search` (SRCH-2) needs `bge-m3`: 80% of [the searches](notes/searches.json)
must be in the first five. [asking.py](asking.py) asks [40 questions](notes/questions.json).
Also `MODEL=views` ([views by date](topic_views.py)) and `MODEL=contradictions` ([canon scenes](contradictions.py)). See [models](comparing.md), [sets](sets.md), [other ways](trying.md).
## Targets

| Target | How it is counted |
| --- | --- |
| No wrong merges | No label holds two different people, places or ideas |
| At least 80% of suggestions right | Items, links and related pairs together |
| At least 60% of related notes found | Pairs of notes that belong together |

## Counting rules

- An item is found when its type and a name for it match, in the same note.
  Capitals, extra spaces and a leading "the" do not matter.
- Saying the same item, link or pair twice counts once; a repeated item or link
  also counts as wrong.
- A link inside a note has no target, as the app keeps only links between notes.
  It must join the right two items, and "causes" and "part of" the right way
  round. The kind is reported apart.

## The sample notes

[notes](notes) holds 40 notes in English: [journal](notes/journal.json),
[idea](notes/idea.json), [story](notes/story.json) and [book](notes/book.json),
with the [related pairs](notes/related.json). Every name, person and event in
them is made up, except well-known books and their authors. Never add real notes.

Some names are traps on purpose: Sam, Tom and Mara are each two different
people. Some notes hold nothing (EXTR-5): see the [marking rule](notes/marking.md).

## An answers file

```json
{"notes": [{"note_id": "journal-03",
            "items": [{"type": "person", "name": "Sam", "entity": "sam-1"}],
            "links": [{"source": "Sam", "kind": "relates_to", "target": "Leeds"}]}],
 "related": [["journal-03", "journal-13"]]}
```

`entity` is the model's own label: two items with one label are merged.

## Tests

[tests/evals](../tests/evals) checks the scorer on fixed answers, that the
sample notes agree with themselves, and the reading run with a pretend model.
