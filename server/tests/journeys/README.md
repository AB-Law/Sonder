# AI journeys

End-to-end tests of the AI work: from writing a note to what is found in it,
what you decide about it, and where your words went on the way.

Other AI tests check one part each. These join the parts, so they catch a fault
that sits between two of them.

## What is real and what is pretend

Real: the database, notes, privacy, the gateway, the Ollama, Anthropic and
OpenAI providers, reading, matching, storing, export and import.

Pretend: only the model at the far end of the connection
([pretend_models.py](pretend_models.py)). It answers by fixed rules, so no model
is called and nothing is spent. How good a real model is belongs to
[AI scoring](../../evals/README.md).

## Not joined yet

A journey reads a note by calling the three steps itself
(`Sonder.read` in [copy_of_sonder.py](copy_of_sonder.py)). The job queue does not
run them until issue 159. Then journeys should run the worker instead.

## The journeys

Each test is named by its number. Run them with `make db`, then
`make test-integration`.

- J1 to J10, [connecting](test_connecting.py): links, shared names, broken
  answers, edits and separate worlds.
- P1 to P7, [privacy](test_privacy_journeys.py): what reaches each model, the
  spending cap and the logs.
- D1 to D5, [decisions and data](test_decisions_and_data.py): removed links,
  your own links, deletion, export and a second account.
