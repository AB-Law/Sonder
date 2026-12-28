# Cloud models

Part of the [AI gateway](README.md). Anthropic (Claude) and OpenAI, each with
your own key, called through Pydantic AI.

## The models

| Company | Default | US dollars per million tokens, in and out | Checked |
| --- | --- | --- | --- |
| Anthropic | `claude-haiku-5-5` | 0.10 and 0.50; 0.50 and 2.50 over 100,000 tokens | [Price page](https://platform.claude.com/docs/en/about-claude/pricing), 2026-12-28 |
| OpenAI | `gpt-6-luna` | 0.10 and 0.50; 0.20 and 0.75 over 272,000 tokens | Not on OpenAI's own page, see below |

OpenAI's website could not be opened when this was built. The model name is in
[OpenAI's own Python library](https://github.com/openai/openai-python/blob/main/src/openai/types/shared/chat_model.py),
and the price is from Pydantic's
[price list](https://github.com/pydantic/genai-prices). Confirm the price before
relying on it for the spending cap.

Another model of the same company can be chosen. Its name must start like that
company's names, so that a key pasted into the wrong box is not stored as one.

## Keys

- A key goes in and never comes out. Only its last four characters are shown.
- It is stored locked. The secret that unlocks it is made the first time, in
  `SONDER_SECRET_FILE` (by default `data/secret/ai-keys.key`; its own volume in
  Docker). It is not in the database, so not in a backup or an export.
- If that file is lost, enter the keys again. Meanwhile the local model works.
- Testing a key looks up the model's name. No note text is sent.

## Rules that must stay true

1. No key appears in a reply, a log, an error message, an export or a backup.
2. A call uses the chosen company only. It never falls over to the other one.
3. The addresses are fixed, so a setting of the computer cannot redirect text.
4. OpenAI is asked not to store the request (`store: false`).
5. The companies' libraries never log below `INFO`: debug logs hold the text.

## Decisions

- The company of the first key saved is the one used, until you choose another.
- No automatic retries: the job queue retries, and each try may cost money.
- A company that is busy or unreachable counts as unavailable, so a job waits.
- The monthly cap is stored (5 US dollars) but not enforced yet, and costs are
  recorded as zero. Both come with the spending cap task.

## Files and tests

[cloud.py](cloud.py) calls the companies, [cloud_models.py](cloud_models.py)
names the models, [cloud_settings.py](cloud_settings.py) saves keys and choices,
[key_vault.py](key_vault.py) locks them, and
[setting_tables.py](setting_tables.py) and
[setting_repository.py](setting_repository.py) hold `ai_setting` and `ai_key`,
made by migration [issue146](../../migrations/versions/issue146_ai_keys.py).

[test_cloud.py](../../tests/ai_gateway/test_cloud.py),
[test_cloud_settings.py](../../tests/ai_gateway/test_cloud_settings.py) and
[test_ai.py](../../tests/api/test_ai.py) cover KEYS-1. They talk to pretend
companies, so nothing here has been tried with a real key.
