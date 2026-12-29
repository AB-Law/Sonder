# Monthly spending cap

Part of the [AI gateway](README.md). All cloud calls in a calendar month (UTC)
may cost at most 5 US dollars per account, across both companies.

## How a cloud call is counted

1. Before the call, its highest possible cost is written to `ai_call` as
   `pending`: one token for each byte sent, and the longest answer allowed.
2. If that would pass the cap, nothing is sent. The local model answers if it
   is there. Otherwise the job waits, and runs when there is room again.
   A [rebuild](../extraction/rebuild.md) with the cloud model never turns to
   the local one here: it pauses.
3. After the call, the figure is replaced by the cost of the tokens the company
   counted.

Two calls at once cannot both fit: each takes a database lock for the account.

## When the real cost is unknown

The figure errs high, so the cap holds:

| What happened | Counted |
| --- | --- |
| The company was busy, or could not be reached | Nothing |
| The key was refused | Nothing |
| It was too slow to answer | The highest possible cost |
| Another error, or Sonder stopped mid-call | The highest possible cost |

## Prices

[prices.py](prices.py) lists each model that can be used. Claude prices are from
[Anthropic's price page](https://platform.claude.com/docs/en/about-claude/pricing),
checked 2026-12-29. A model that is not listed cannot be chosen or called.

This counts only Sonder's own calls, at list price. For a second guard, set a
spending limit on the company's own site as well.

## Telling you

`CloudSettings.spending(owner)`, at `GET /ai/spending`, gives the amount spent,
the cap, whether cloud work is paused and the date it starts again. The AI
settings screen shows it and changes the cap, up to 1,000 US dollars, with
`PUT /ai/spending/cap`.

## Files and tests

[spending.py](spending.py) counts, and migration
[issue147](../../migrations/versions/issue147_spending_cap.py) allows `pending`.
[test_spending.py](../../tests/ai_gateway/test_spending.py) is COST-1;
[test_prices.py](../../tests/ai_gateway/test_prices.py) checks the sums.
