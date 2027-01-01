# Cloud search models

Part of the [AI gateway](README.md). In the cloud, an account may pick OpenAI's
`text-embedding-3-small` or `text-embedding-3-large` for
[search by meaning](embeddings.md) and related notes. It is off until picked and
needs an OpenAI key.

| Model | US dollars per million tokens | Checked |
| --- | --- | --- |
| `text-embedding-3-small` | 0.02 | Third-party price pages, 2027-01-01 |
| `text-embedding-3-large` | 0.13 | The same |

## Rules that must stay true

1. Only paragraphs a cloud may read, and typed search words, are sent.
2. A question asked of "This computer" is not sent.
3. Each call is counted under the [monthly limit](spending.md).

## Decisions

- Private paragraphs still use `bge-m3`. A note with both waits for your own
  computer before anything is paid for.
- Two models' numbers are never compared, so a private paragraph is never
  related to a cloud one. Search lists their results in turn.
- A paragraph counts as close from 0.3 with these models, and 0.45 with
  `bge-m3`. The 0.3 is a guess that has not been tried on real writing. Space
  suggestions keep bge-m3's limits.
- A change of choice or key queues a job, and the worker reads again the notes
  whose numbers came from another model.

## Files and tests

[cloud_search.py](cloud_search.py), [embedding_calls.py](embedding_calls.py) and
[setting_events.py](setting_events.py), tested by
[test_cloud_search.py](../../tests/ai_gateway/test_cloud_search.py) with a
pretend OpenAI. Nothing here has been tried with a real key.
