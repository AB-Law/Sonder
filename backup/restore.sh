#!/usr/bin/env bash
# restore.sh <backup file> [--replace]
# Everything is unpacked and checked beside the current data, which is only
# replaced at the end.
set -euo pipefail
source "$(dirname "$0")/common.sh"

usage="Say which backup: restore <file in the backup folder> [--replace]"
[[ $# -ge 1 && $# -le 2 && ${2:---replace} == --replace ]] || fail "$usage"
# A Windows or Linux path to the file works too.
name=${1##*[\\/]}
replace=${2:-}
[[ -f /backups/$name ]] || fail "There is no file $name in the backup folder."

others=$(query postgres "SELECT count(*) FROM pg_stat_activity
    WHERE datname = '$PGDATABASE' AND backend_type = 'client backend'")
[[ $others == 0 ]] || fail "Sonder is running. Stop it first: docker compose stop api worker"

has_account=f
if [[ $(query "$PGDATABASE" "SELECT to_regclass('public.account') IS NOT NULL") == t ]]; then
    has_account=$(query "$PGDATABASE" "SELECT EXISTS (SELECT FROM account)")
fi
[[ $has_account == f || $replace == --replace ]] ||
    fail "Sonder already has data here. Add --replace to swap it for the backup."

work=$(mktemp -d)
staging=$files/.restore
trap 'rm -rf "$work" "$staging"' EXIT
tar --directory="$work" --extract --file="/backups/$name" \
    database.dump files.tar counts.txt

if [[ $has_account == t ]]; then
    echo "First, a backup of what is here now."
    ALLOW_MISSING=yes bash "$(dirname "$0")/backup.sh"
fi

query postgres "DROP DATABASE IF EXISTS sonder_restore WITH (FORCE)"
query postgres "CREATE DATABASE sonder_restore"
pg_restore --exit-on-error --no-owner --dbname=sonder_restore "$work/database.dump"
psql --dbname=sonder_restore --no-psqlrc --set=ON_ERROR_STOP=1 -qAt \
    --file="$(dirname "$0")/count_rows.sql" >"$work/restored.txt"
diff "$work/counts.txt" "$work/restored.txt" ||
    fail "The restored counts do not match the backup. Nothing was replaced."

rm -rf "$staging"
mkdir -p "$staging"
tar --directory="$staging" --extract --file="$work/files.tar"
query sonder_restore "SELECT owner_id || '/' || id FROM image" >"$work/images.txt"
missing=$(missing_images "$work/images.txt" "$staging")
[[ -z $missing ]] || echo "Warning, the backup has no file for: $missing" >&2

# Old sign-ins would come back with the data, so every browser signs in again.
query sonder_restore "TRUNCATE sign_in"

# Left behind only if an earlier restore was cut off.
query postgres "DROP DATABASE IF EXISTS sonder_replaced WITH (FORCE)"
psql --dbname=postgres --no-psqlrc --set=ON_ERROR_STOP=1 -q --single-transaction \
    --command="ALTER DATABASE \"$PGDATABASE\" RENAME TO sonder_replaced" \
    --command="ALTER DATABASE sonder_restore RENAME TO \"$PGDATABASE\""

find "$files" -mindepth 1 -maxdepth 1 ! -path "$staging" -exec rm -rf {} +
find "$staging" -mindepth 1 -maxdepth 1 -exec mv --target-directory="$files" {} +
# 999 is the user the API runs as (server/Dockerfile).
chown -R 999:999 "$files"
query postgres "DROP DATABASE sonder_replaced WITH (FORCE)"

echo "Restored $name. Counts match:"
cat "$work/counts.txt"
