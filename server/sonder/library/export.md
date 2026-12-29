# Export

Everything the signed-in person has written, as a zip file. While signed in,
open `/api/export/markdown` or `/api/export/json` on the web app's address. There
is no button yet.

## Markdown

For reading in other apps.

| Folder | Holds |
| --- | --- |
| `notes/` | One file for each note, named after it |
| `journal/` | Daily pages, named by date |
| `inbox/` | Captured thoughts not sorted yet |
| `images/` | The pictures |

A file starts with the note's ID, dates, type, fields, tags, collections and
spaces, and ends with its accepted links as links to the other files, saying
which AI found. It holds the newest
text only. Font, size and alignment have no Markdown, so they are left out. A
link made with @ reads as the name it was made with.

## JSON

`sonder.json`, plus `images/`. Its shape is
[export_schemas.py](export_schemas.py), with `format_version` 1. It is meant to
be imported again, so it also holds:

- every version
- removed paragraphs
- links in every review state
- what AI found: the people, places and ideas, and where each appears
- what you rejected, in `decisions`
- map positions
- who may read each note
- spaces with their switches, blocks and whether each is kept separate, their
  notes with each one's status, and
  their timelines, which the Markdown export leaves out
- the values of a note's earlier types

## Load it again

Into a Sonder that has an account and no writing yet. Create the account in the
web app, put the zip in a folder called `imports`, then run:

```sh
docker compose run --rm --build -v "${PWD}/imports:/imports:ro" api python -m sonder.cli.import_json /imports/sonder-json-2026-12-28.zip
```

Without Docker, in `server/`:
`uv run python -m sonder.cli.import_json <path to the zip>`.

Everything becomes the account's own, with the same IDs and dates. The account
and its preferences are not in an export, so set the time zone again.

## Decisions

- Accounts, password hashes, sign-ins and preferences are never exported.
- The record of AI calls (`ai_call`) is left out: it holds no writing.
- API keys and the chosen cloud model (`ai_key`, `ai_setting`) are left out. A
  key never leaves Sonder.
- The AI work notes are waiting for (`ai_job`) is left out. After an import,
  `python -m sonder.cli.queue_ai` queues it again.
- Everything is read in one snapshot, so a save made during an export cannot
  leave it half in.
- A picture whose file is missing is said to be missing, and the export goes on.
- An older copy of Sonder cannot load an export that has decisions in it.
- A test fails when a new table is added, until it is exported or listed as left
  out. A table that is exported must be restored too: PORT-1 compares the two.
- An import is all or nothing: one database transaction, and new image files are
  removed if it fails.
- A file is refused if its format version differs, a picture does not match its
  fingerprint or is left out, or its records do not fit together.
- The zip is read, never unpacked, so its file names reach no path on disk.
- Loading is a command, not a web page, so there is no upload size limit.
