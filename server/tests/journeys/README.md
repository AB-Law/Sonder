# AI journeys

End-to-end tests of the AI work: from writing a note to what is found in it,
what you decide about it, and where your words went on the way.

Other AI tests check one part each. These join the parts, so they catch a fault
that sits between two of them.

## What is real and what is pretend

Real: the database, notes, privacy, the gateway, the Ollama, Anthropic and
OpenAI providers, the job queue and worker, reading, matching, storing, export and import.

Pretend: only the model at the far end of the connection
([pretend_models.py](pretend_models.py)). It answers by fixed rules, so no model
is called and nothing is spent. How good a real model is belongs to
[AI scoring](../../evals/README.md).

## How a journey runs

It writes notes and then runs the real worker (`Sonder.work` in
[copy_of_sonder.py](copy_of_sonder.py)), with no wait after a save. Doubtful
matches are not stored until issue 163, so journeys ask for them again.

## The journeys

Each test is named by its number. Run them with `make db`, then
`make test-integration`.

- J1 to J10, [connecting](test_connecting.py): links, shared names, broken
  answers, edits and separate worlds.
- P1 to P8, [privacy](test_privacy_journeys.py): what reaches each model, the
  spending cap and the logs.
- Q1 to Q4, [waiting](test_waiting.py): the queue between saving and reading.
- D1 to D5, [decisions and data](test_decisions_and_data.py): removed links,
  your own links, deletion, export and a second account.
- R1 to R5, [reading everything again](test_rebuilding.py): decisions, a new
  model, privacy, a model that stops and a second account.
- M1 to M4, [the "Me" page](test_me.py): Keep and Reject through edits, a
  rebuild and export, private pages and a second account.

Two journeys run in a real browser, with `make e2e`. Each writes notes and runs
the worker with a pretend model ([browser_worker.py](browser_worker.py)):

- [ai-links.spec.ts](../../../web/e2e/ai-links.spec.ts): an AI link is still
  there after the note is edited.
- [ai-again.spec.ts](../../../web/e2e/ai-again.spec.ts): a connection you kept is
  still on the "Me" page after everything is read again.
