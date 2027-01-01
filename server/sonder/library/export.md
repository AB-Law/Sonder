# Export

Everything the signed-in person has written, as a zip file. The buttons are
under Settings, General, "Your data". They open `/api/export/markdown` and
`/api/export/json`.

## Markdown

For reading in other apps.

| Folder | Holds |
| --- | --- |
| `notes/` | One file for each note, named after it |
| `journal/` | Daily pages, named by date |
| `inbox/` | Captured thoughts not sorted yet |
| `images/` | The pictures |
| `schedule.md` | The schedule entries, if there are any |

A file starts with the note's ID, dates, type, fields, tags, collections and
spaces, and ends with its accepted links as links to the other files, saying
which AI found. It holds the newest
text only. Font, size and alignment have no Markdown, so they are left out. A
link made with @ reads as the name it was made with. A web link stays a link
([markdown_links.py](markdown_links.py)).

## JSON

`sonder.json`, plus `images/`. Its shape is
[export_schemas.py](export_schemas.py), with `format_version` 1. It is meant to
be imported again, so it holds everything each module keeps for you: every
version, removed paragraphs, and links in every review state. What you rejected
is in `decisions`. Timelines are in the JSON only, not in the Markdown.

Only the current set of AI results is exported: a
[new set](../graph/result_sets.md) is not finished.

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

- Passwords, sign-ins, preferences and API keys are never exported. Every table
  that stays behind, and why, is in
  [holdings](../../tests/library/holdings/__init__.py).
- Everything is read in one snapshot, so a save made during an export cannot
  leave it half in.
- A picture whose file is missing is said to be missing, and the export goes on.
- An older copy of Sonder cannot load an export that has decisions in it.
- A test fails when a new table is added, until its module says whether it is
  exported. A table that is exported must be restored too: PORT-1 compares the two.
- An import is all or nothing: one database transaction, and new image files are
  removed if it fails.
- A file is refused if its format version differs, a picture does not match its
  fingerprint or is left out, or its records do not fit together.
- The zip is read, never unpacked, so its file names reach no path on disk.
- Loading is a command, not a web page, so there is no upload size limit.
