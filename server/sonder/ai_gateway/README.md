# AI gateway

The only code allowed to call an AI model. It decides where text may go, enforces the spending cap and records every call.

## Public functions

Nothing yet. This module is a placeholder. Other modules will use only its `service.py`.

## Rules that must stay true

1. Journal and Inbox text never goes to a cloud model unless you opt in.
2. The strictest privacy setting in a request wins.
3. Private jobs wait while the local model is off. They never go to the cloud.
4. Text marked "no AI" goes to no model.
5. Callers pass passage IDs, and the gateway looks up privacy itself.

## Decisions

- Not built yet. See [the layer rule](../../README.md#layers).

## Tests

No tests yet. Its planned test cases are PRIV-1 to PRIV-8, COST-1 and KEYS-1.

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
