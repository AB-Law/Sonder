# Trying other ways to read notes

Part of [AI scoring](README.md). These are experiments on the
[bigger set](sets.md). The app does none of this.

```sh
cd server
uv run python -m evals.waiting answers.json   # ideas wait for a second note
make db                                       # in the top folder, for the rest
uv run python -m evals.known_names --save answers.json
uv run python -m evals.shortlist --embed-name text-embedding-bge-m3
```

`python -m evals --save answers.json` keeps a run's answers for the first one.

- [waiting.py](waiting.py): an idea is shown once two notes mention it. It asks
  no model. `--join-names` makes ideas with one name one idea.
- [known_names.py](known_names.py): the model is told what earlier notes mention
  and says which of them it means. It costs money with OpenAI.
- [shortlist.py](shortlist.py): how many related pairs are among the few notes
  the app compares, which is free. `--save` keeps how close each note is.
  `--model openai --save related.json` then asks the model about them.
  `--kept-aside` looks for the held-back pairs.

## Pass marks

At least 80% of what is shown is right, at least 75% of what is listed is still
shown, no wrong merges, and at least 80% of what is found again is joined to what
it was before. For the shortlist, at least 80% of the pairs are compared.

## Tests

[test_trying.py](../tests/evals/test_trying.py) and
[test_trying_runs.py](../tests/evals/test_trying_runs.py), with pretend models.
