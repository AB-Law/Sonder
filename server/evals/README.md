# AI scoring

Gives AI quality a number, like a test report. Made-up notes go in, and the
score says what a model found, missed, got wrong and wrongly merged.

```sh
make eval MODEL=perfect          # a pretend model, to see the report
make eval ANSWERS=answers.json   # score a file of answers
make db && make eval MODEL=local # your own model
make db && make eval MODEL=search # score search by meaning
make db && cd server && uv run python -m evals.connections # the "Me" page
```

`MODEL=local` has [extraction](../sonder/extraction/README.md) read the notes in
a throwaway database, with [the local model](../sonder/ai_gateway/local-model.md).
It also scores [related notes](../sonder/extraction/relating.md), with `bge-m3`.
`MODEL=search` (SRCH-2) needs `bge-m3`: 80% of [the searches](notes/searches.json)
must have their note in the first five results. `make check` skips these.
## Comparing other models

A model in [LM Studio](https://lmstudio.ai) or at OpenAI can be scored too. The
app itself does not use these; only the made-up notes reach them.

```sh
cd server
uv run python -m evals --model lmstudio --name qwen/qwen3.5-9b
uv run python -m evals --model openai            # or --name another-model
uv run python -m evals.connections --model openai
```

Add `--url http://localhost:PORT/v1` if LM Studio is not on port 1234. For
OpenAI, put `OPENAI_API_KEY=...` in `.env` in the top folder; each run costs
money and prints about how much. Related notes are only scored with `--related`,
which needs `bge-m3` in Ollama.

## Targets

| Target | How it is counted |
| --- | --- |
| No wrong merges | No label holds two different people, places or ideas |
| At least 80% of suggestions right | Items, links and related pairs together |
| At least 60% of real links found | Links inside notes |

## Counting rules

- An item is found when its type and a name for it match, in the same note.
  Capitals, extra spaces and a leading "the" do not matter.
- Saying the same item, link or pair twice counts once; a repeated item or link
  also counts as wrong.
- A link is found when it joins the right two items. "causes" and "part of" must
  point the right way. The kind is reported apart and does not fail a target.

## The sample notes

[notes](notes) holds 40 notes in English: [journal](notes/journal.json),
[idea](notes/idea.json), [story](notes/story.json) and [book](notes/book.json),
with the [related pairs](notes/related.json). Every name, person and event in
them is made up, except well-known books and their authors. Never add real notes.

Some names are traps on purpose: Sam, Tom and Mara are each two different
people. Some notes have nothing worth linking (EXTR-5).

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
