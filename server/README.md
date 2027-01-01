# Backend

One Python codebase that runs as two programs, an API and a worker, sharing one
PostgreSQL database with pgvector.

## Layers

A module may only use modules in the layers below it. Modules in the same layer
may not use each other. `make layers` enforces this.

| Layer | Modules |
| --- | --- |
| Entry | [api](sonder/api/README.md), [worker](sonder/worker/README.md), [cli](sonder/cli/README.md) |
| Features | [extraction](sonder/extraction/README.md), [assistant](sonder/assistant/README.md), [library](sonder/library/README.md) |
| Knowledge | [graph](sonder/graph/README.md), [spaces](sonder/spaces/README.md), [schedule](sonder/schedule/README.md), [search](sonder/search/README.md) |
| AI | [ai_gateway](sonder/ai_gateway/README.md) |
| Notes | [notes](sonder/notes/README.md) |
| Accounts | [accounts](sonder/accounts/README.md) |
| Base | [database](sonder/database/README.md), then [settings.py](sonder/settings.py) |

[evals](evals/README.md) is not a module: it scores AI models on made-up notes.

## Settings

Settings are environment variables that start with `SONDER_`.

| Variable | Default |
| --- | --- |
| `SONDER_DATABASE_URL` | `postgresql://sonder:sonder@localhost:47312/sonder` |
| `SONDER_STORAGE_LIMIT_MB` | `2048`. What one account can keep, [when hosted](sonder/library/storage.md) |
| `SONDER_SECURE_COOKIE` | `false`. Set `true` only when served over https |
| `SONDER_FILES_DIR` | `data/files`, the images in notes. `/data/files` in Docker |
| `SONDER_SECRET_FILE` | `data/secret/ai-keys.key`, which unlocks saved [API keys](sonder/ai_gateway/cloud-models.md) |
| `SONDER_OLLAMA_URL` | `http://localhost:11434`. `http://host.docker.internal:11434` in Docker |
| `SONDER_OLLAMA_MODEL` | Empty, which means `gemma4:12b`. [Choices](sonder/ai_gateway/local-model.md) |

The default password is only safe because the database listens on this computer
alone. Change it before the database is reachable from anywhere else.

## Shape of a module

Add each file when the module first needs it.

| File | Job |
| --- | --- |
| `README.md` | Explains the module |
| `service.py` | The only file other modules may use |
| `schemas.py` | The typed data going in and out |
| `repository.py` | The only file that talks to the database |
| `tables.py` | The module's database tables |
| Named rule files | One business rule each, with no database or AI calls |

## Making a change

1. Read the module's README.
2. Write the test in `tests/<module>/`, naming its test case ID.
3. Make the change.
4. Update the README if a rule, decision or public function changed.
5. Run `make check`.

## Limits

| Rule | Limit | Checked by |
| --- | --- | --- |
| Complexity per function | 8 | Ruff |
| Inputs per function | 5 | Ruff |
| Statements per function | 30 | Ruff |
| Lines per file | 300 | [checks](checks/README.md) |
| Types | strict | Pyright |
| Layer rule | no exceptions | Import Linter |
| READMEs | present, short, links work | [checks](checks/README.md) |

The limits and settings for the tools are in [pyproject.toml](pyproject.toml).
The rule that other modules use only `service.py` is checked in review, not yet
by a tool.
