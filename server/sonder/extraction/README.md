# Extraction

Turns a note into suggested entities, links and claims. It is in the features layer.

## Public functions

Nothing yet. This module is a placeholder. Other modules will use only its `service.py`.

## Rules that must stay true

1. An item is dropped if its quote is not really in the note.
2. A result for an older version of a note is thrown away.
3. It reaches a model only through the AI gateway.

## Decisions

- Not built yet. See [the layer rule](../../README.md#layers).

## Tests

No tests yet. Its planned test cases are EXTR-1 to EXTR-6, CONN-1 and REVW-3.

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
