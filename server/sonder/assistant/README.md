# Assistant

Chat with citations, and the Home page. It is in the features layer.

## Public functions

[The Home page's data](home.md) is `Home` in [home_service.py](home_service.py).
The chat is not built yet; other modules will use its `service.py`.

## Rules that must stay true

1. It reads and never writes.
2. Every point it makes cites a passage that exists.

## Decisions

- The chat is not built yet. See [the layer rule](../../README.md#layers).

## Tests

[Home's tests](home.md#tests). The chat's planned test cases are ASST-1 to ASST-3.

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
