# Assistant

Chat with citations, and the Home page. It is in the features layer.

## Public functions

[The Home page's data](home.md) is `Home` in [home_service.py](home_service.py).
[Answers with quotes](answers.md) are `Assistant` in
[answer_service.py](answer_service.py). The chat screen is not built yet.

## Rules that must stay true

1. It reads and never writes.
2. Every point it makes cites a passage that exists.

## Decisions

- Only quotes are checked by code. See [the answers](answers.md#decisions) and
  [the layer rule](../../README.md#layers).

## Tests

[Home's tests](home.md#tests) and [the answers' tests](answers.md#tests).

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
