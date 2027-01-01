# AI gateway

The only code allowed to call an AI model. It decides where text may go and
records every call. Cloud calls stop at a [monthly cap](spending.md).

## Public functions

Other modules use only [service.py](service.py).

| Method | Does |
| --- | --- |
| `AiGateway.ask(owner, AiRequest, shape)` | Checks, calls one model, returns its answer as `shape` |
| `AiGateway.ask_question(owner, QuestionRequest, shape)` | A [typed question](questions.md), answered where asked |
| `AiGateway.embed(owner, AiRequest)` | [Embeddings](embeddings.md), on your own computer unless a [cloud model](cloud-search.md) is picked |
| `AiGateway.calls(owner)` | The record of the owner's calls |
| `CloudSettings` | Saves, tests and removes [keys](cloud-models.md), and chooses the model |
| `CloudSettings.runs_on(owner)` | Where the account chose to run AI |
| `CloudSettings.cloud_model(owner)` | The chosen cloud model, or nothing without its key |
| `CloudSettings.spending(owner)` | This month's cost against the [cap](spending.md) |
| `AccountModels.gateway(owner)` | A gateway to that account's own models |
| `AccountModels.choosing(place)` | The same, kept to local or cloud, for a [rebuild](../extraction/rebuild.md) |
| `LocalSettings` | Keeps the [model you chose](local-model.md), and says whether it can be used |

An `AiRequest` is a task name and passage IDs. Every refusal is a `GatewayError`.
A `Provider` is one model: `LocalSettings.local_model(owner)` gives the chosen
one on [your computer](local-model.md), `cloud_model` one of a
[company](cloud-models.md), and `StandInProvider` is the pretend one for tests.

## The files

- [routing.py](routing.py): where a request may go, with no database.
- [gateway.py](gateway.py): reading, calling and recording.
- [account_models.py](account_models.py): which models an account can use.
- [providers.py](providers.py) and [stand_in.py](stand_in.py): models.
- [ollama.py](ollama.py), [ollama_messages.py](ollama_messages.py) and
  [local_models.py](local_models.py): the [local model](local-model.md).
- [ollama_embedder.py](ollama_embedder.py): [embeddings](embeddings.md).
- [embedding_calls.py](embedding_calls.py), [cloud_search.py](cloud_search.py)
  and [setting_events.py](setting_events.py):
  [cloud search models](cloud-search.md).
- [own_server.py](own_server.py), [openai_style.py](openai_style.py) and
  [anthropic_style.py](anthropic_style.py): a [server you chose](local-model.md).
- `cloud*.py`, `setting_*.py` and [key_vault.py](key_vault.py): the
  [cloud models](cloud-models.md).
- [schemas.py](schemas.py): the data and the refusals.
- [repository.py](repository.py), [tables.py](tables.py): the `ai_call` table,
  made by migration [issue144](../../migrations/versions/issue144_ai_calls.py).

## Rules that must stay true

1. Journal and Inbox text never goes to a cloud model unless you opt in.
2. The strictest privacy setting in a request wins.
3. Private jobs wait while the local model is off. They never go to the cloud.
4. Text marked "no AI" goes to no model.
5. Callers pass passage IDs, and the gateway looks up privacy itself.
6. No text is recorded, logged or put in an error message.
7. A model is local only at an address of your own, and only if Ollama says it
   runs there or [you say so](local-model.md).
8. Nothing goes to a company or an online server until the account chooses it.
   A saved key alone is not a choice.

## Decisions

- What a note's [space is about](../spaces/README.md) goes along with it, to
  the same model. So a cloud gets it only with text a cloud may read. The
  gateway is handed the way to read it, as it may not use spaces.
- Text and privacy are read together, at the moment of the call.
  [Notes](../notes/privacy.md) alone says who may read what.
- If one paragraph cannot be read, the whole request is refused.
- Each account chooses where AI runs (`runs_on` in `ai_setting`): this
  computer, which is the default, a company, or an online server of its own. A
  hosted server has only the companies.
- Text the cloud may read goes to the chosen cloud model, or to the local one
  when there is none. A call that fails is not sent to another model.
- A provider's own error is dropped, because it may quote the text sent.
- `ai_call` names no note, so deleting a note does not lower the recorded spend.
  It is left out of the export.
- The worker's [AI jobs](../extraction/README.md) ask the gateway. The
  endpoints only manage [keys and the cloud model](../api/ai.py) and the
  [local model](../api/ai_local.py).

## Tests

[tests/ai_gateway](../../tests/ai_gateway/test_gateway.py) covers PRIV-1, PRIV-8,
mixed private and public text and two accounts;
[test_routing.py](../../tests/ai_gateway/test_routing.py) the routing rules.
PRIV-4 is covered at the gateway.
COST-1 is in [spending](spending.md#files-and-tests).
KEYS-1 and the [cloud models](cloud-models.md) have tests of their own.
[test_local_models.py](../../tests/ai_gateway/test_local_models.py) covers PRIV-7
and [test_ollama.py](../../tests/ai_gateway/test_ollama.py) talks to a pretend
Ollama. PRIV-5 is tested with the [AI queue](../extraction/README.md).

## Where to look next

- [How the backend fits together](../../README.md)
- Privacy rules: [decision 0002](../../../docs/decisions/0002-privacy.md)
