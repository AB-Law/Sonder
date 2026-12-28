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

A file starts with the note's ID, dates, type, fields, tags and collections, and
ends with its accepted links as links to the other files. It holds the newest
text only. Font, size and alignment have no Markdown, so they are left out. A
link made with @ reads as the name it was made with.

## JSON

`sonder.json`, plus `images/`. It is meant to be imported again, so it also holds
every version, removed paragraphs, links in every review state, map positions and
the values of a note's earlier types. Its shape is
[export_schemas.py](export_schemas.py), with `format_version` 1.

## Decisions

- Accounts, password hashes, sign-ins and preferences are never exported.
- Everything is read in one snapshot, so a save made during an export cannot
  leave it half in.
- A picture whose file is missing is said to be missing, and the export goes on.
- `decisions` is empty: there is no log of decisions yet.
- A test fails when a new table is added, until it is exported or listed as left
  out.
