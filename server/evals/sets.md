# Scoring the bigger sets

Part of [AI scoring](README.md). Besides the 40 sample notes there are
[a year of notes](year/README.md) and [LitBank passages](litbank/README.md).

```sh
make db && cd server
uv run python -m evals --model local --set year              # tune on these
uv run python -m evals --model local --set year --kept-aside # confirm on these
uv run python -m evals --model local --set litbank
uv run python -m evals --model search --set year             # search, all notes
uv run python -m evals.rebuild --model local                 # rebuild check
```

`lmstudio` and `openai` work as in [comparing models](comparing.md). A run on
the year takes many times as long as one on the samples.

## What differs from the samples

- Something only fine to mention counts neither way. So does an idea in LitBank.
- The link and related lists are not complete, so "share right" counts people
  and things only. The share of related notes found is as before.

## Merges across notes

Each note is matched to what earlier notes hold, as in the app, so the same
thing keeps one label. Two different things under one label is a wrong merge,
in every set.

## Rebuild check

[rebuild.py](rebuild.py) reads the notes, rejects up to three items and merges
up to three that were left apart, reads everything again and accepts. It passes
if something was rejected and nothing decided was undone. It does not look at
related notes.
