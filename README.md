# Sonder

A private personal knowledge graph, journal and creative writing app. You write
freely, and Sonder links what you write. You can write notes and
a journal, link and search them, and arrange them in spaces.

## Start it

You need Docker. In this folder, run:

```sh
docker compose up --build
```

This starts the database, the API, the worker and the web app. Open
<http://127.0.0.1:47310> and choose "Create account". The API's own page is at
<http://127.0.0.1:47311/docs>. Everything listens on this computer only. Press
Ctrl+C to stop; your notes are kept.

### Other ports

If something else uses a port, make a file called `.env` in this folder and set
the ones you want to change. These are the defaults:

```sh
SONDER_WEB_PORT=47310
SONDER_API_PORT=47311
SONDER_DB_PORT=47312
```

Docker, `make` and `npm run dev` all read it. A browser keeps what it saved for
one address apart from another, so after changing the web port, sign in again.
Text written offline and not yet saved stays with the old address.

## The local AI model

Private writing is only ever read by a model on your own computer, run by
[LM Studio](https://lmstudio.ai), [Ollama](https://ollama.com/download) or
similar. You choose it under Settings, then AI. A couple of minutes after you stop writing,
the worker reads the note and links it to your other notes. Without a model,
notes wait and saving works as usual. To set it up with Ollama:

1. Install Ollama.
2. Switch its cloud models off: in the file `.ollama/server.json` in your user
   folder, put `{"disable_ollama_cloud": true}`, then restart Ollama.
3. Download the model, about 8 GB: `ollama pull gemma4:12b`.

On Linux with Docker, and for other programs and models, see
[the local model](server/sonder/ai_gateway/local-model.md).

## Forgot your password?

On the computer that runs Sonder, in this folder:

```sh
docker compose run --rm api python -m sonder.cli.reset_password
```

It asks for the new password twice without showing it, then signs out every
browser. Your notes are not touched. There is no reset by email or web page.

## Back up and restore

```sh
docker compose run --rm backup
```

This writes your notes and images to one file in `backups/`. It is not
encrypted. To restore it, see [backup](backup/README.md).
## Take your writing out

Open Settings. Under "Your data", download your notes as Markdown files, or
[everything, as data](server/sonder/library/export.md). The files are not
encrypted, and they include your journal. "Delete account" is there too: it
removes everything, apart from backup files you made.

A JSON export can be [loaded into an empty Sonder](server/sonder/library/export.md#load-it-again).

## Work on it

You need [uv](https://docs.astral.sh/uv/), [Node](https://nodejs.org/) 24,
Docker and `make`.

| Command | What it does |
| --- | --- |
| `make setup` | Install Python and all libraries |
| `make check` | Every code limit and the fast tests |
| `make db` then `make test-integration` | Tests against a real database |
| `make client` | Make the web app's API client again |
| `make e2e` | Browser tests of the whole app |
| `make db migrate api` | Run the API with reload on file changes |
| `make worker` | Run the background worker |
| `make backup`, `make restore FILE=<name>` | [Back up and restore](backup/README.md) |
| `make restore-test` | Back up and restore a test copy in Docker |
| `make eval MODEL=perfect` | [Score an AI model](server/evals/README.md) on made-up notes |
| `make format` | Tidy the code |

## Map

| Part | What it does |
| --- | --- |
| [web](web/README.md) | The app in your browser |
| [browser tests](web/e2e/README.md) | Playwright tests of the whole app |
| [backup](backup/README.md) | Copies your data to one file and back |
| [hosting](hosting/README.md) | Puts one Sonder online for invited people |
| [server](server/README.md) | The backend: layers and how to change it |
| [api](server/sonder/api/README.md) | Answers web requests |
| [worker](server/sonder/worker/README.md) | Runs background jobs |
| [cli](server/sonder/cli/README.md) | Commands run on this computer |
| [extraction](server/sonder/extraction/README.md) | Turns notes into suggestions |
| [assistant](server/sonder/assistant/README.md) | Chat with citations, and Home |
| [library](server/sonder/library/README.md) | Imports, files and export |
| [graph](server/sonder/graph/README.md) | Links, claims and your decisions |
| [spaces](server/sonder/spaces/README.md) | Spaces, templates and timelines |
| [schedule](server/sonder/schedule/README.md) | What is planned on which day |
| [search](server/sonder/search/README.md) | Search by word and meaning |
| [ai_gateway](server/sonder/ai_gateway/README.md) | The only way to an AI model |
| [notes](server/sonder/notes/README.md) | Your writing and its versions |
| [accounts](server/sonder/accounts/README.md) | Sign-in and consent |
| [database](server/sonder/database/README.md) | The PostgreSQL connection |
| [migrations](server/migrations/README.md) | Every database change, in order |
| [checks](server/checks/README.md) | Scripts that fail the build |
| [AI scoring](server/evals/README.md) | Made-up notes that give AI quality a number |
| [designs](docs/design/README.md) | Clickable designs of the screens |
| [decisions](docs/decisions/README.md) | Choices that affect several modules |

## Licence

Personal, non-commercial use on your own device. No hosting, sharing or reuse in
other projects. See [LICENSE](LICENSE).
