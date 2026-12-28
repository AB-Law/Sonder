#!/usr/bin/env bash
# Writes one file to /backups with the database, the images and the row counts.
# The app can stay running.
set -euo pipefail
source "$(dirname "$0")/common.sh"

[[ $(query "$PGDATABASE" "SELECT to_regclass('public.account') IS NOT NULL") == t ]] ||
    fail "There is nothing to back up yet. Start Sonder first."

name="sonder-$(date -u +%Y%m%d-%H%M%S).tar"
[[ ! -e /backups/$name ]] || fail "$name is already there. Try again in a second."
work=$(mktemp -d)
trap 'rm -rf "$work" "/backups/$name.part"' EXIT

# The dump, the counts and the image list all see the database at one moment.
WORK=$work psql --no-psqlrc --set=ON_ERROR_STOP=1 -qAt \
    --set=counts="$work/counts.txt" --set=images="$work/images.txt" \
    --set=script="$(dirname "$0")/count_rows.sql" <<'SQL'
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SELECT pg_export_snapshot() AS snapshot \gset
\setenv SNAPSHOT :snapshot
\! pg_dump --format=custom --snapshot="$SNAPSHOT" --file="$WORK/database.dump" && touch "$WORK/dumped"
\o :counts
\i :script
\o :images
SELECT owner_id || '/' || id FROM image;
\o
COMMIT;
SQL
[[ -e $work/dumped ]] || fail "The database could not be copied."

# Files are written before their row and never changed, so copying them after
# the dump misses none. Status 1 only means a new one arrived meanwhile.
status=0
tar --directory="$files" --exclude='*.part' --create --file="$work/files.tar" . ||
    status=$?
((status <= 1)) || fail "The images could not be copied."

mkdir "$work/check"
tar --directory="$work/check" --extract --file="$work/files.tar"
missing=$(missing_images "$work/images.txt" "$work/check")
if [[ -n $missing ]]; then
    echo "Images with no file:" >&2
    echo "$missing" >&2
    # A restore that replaces broken data still wants a copy of what is left.
    [[ ${ALLOW_MISSING:-} == yes ]] || fail "No backup was made."
fi

tar --directory="$work" --create --file="/backups/$name.part" \
    database.dump files.tar counts.txt
mv "/backups/$name.part" "/backups/$name"
echo "Backup written: $name"
