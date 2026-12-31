# Backup and restore

One file holds everything: your account, notes and settings (the database) and
the images in your notes. It is for Sonder started with `make up` or
`docker compose up`. Run these in the Sonder folder.
A [hosted server](../hosting/README.md) also sends it away, encrypted.

## Back up

```sh
docker compose run --rm backup
```

Sonder can stay running. The file appears in `backups/` as
`sonder-<date>-<time>.tar`, with the time in UTC. Set `SONDER_BACKUP_DIR` to
write it to another folder or drive.

Saved API keys are in it only in locked form. The secret that unlocks them is
not, so on a new computer, enter the keys again.

**The file is not encrypted.** Anyone who has it can read your journal. Keep a
copy on another drive, somewhere only you can open.

## Restore

```sh
docker compose stop api worker
docker compose run --rm restore sonder-20260101-090000.tar
docker compose up --build
```

On a new computer, copy the file into `backups/` first. Where there is already
an account, add `--replace` after the file name: it backs up what is there, then
swaps it for the file.

After a restore, sign in again with the password you had when the backup was
made. A backup from a newer Sonder cannot be opened by an older one.

With `make`: `make backup`, and `make restore FILE=<name>` (add `REPLACE=yes`
to replace).

## Rules that must stay true

1. A backup holds every table and every image, or it is not written.
2. A restore replaces nothing until the file is unpacked and its row counts
   match.
3. A restore never leaves old sign-ins working.

## Tests

[The round trip](../server/tests/backup/test_round_trip.py) (`BACK-1`) runs the
real containers: `make restore-test`. A
[weekly workflow](../.github/workflows/backup.yml) runs it too. It uses its own
containers and data, never yours, but needs ports 47321 and 47322 free.
