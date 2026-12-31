#!/usr/bin/env bash
# The server's nightly job: back up, send the copy away, check that every part
# is running, and only then call the heartbeat address.
set -euo pipefail
cd "$(dirname "$0")/.."

# A value from .env, or nothing.
setting() {
    sed -n "s/^$1=//p" .env | tail -n 1
}

said=$(docker compose run --rm -T backup)
echo "$said"
name=$(sed -n 's/^Backup written: //p' <<<"$said")
docker compose run --rm -T offsite send "$name"

# The copies here are for quick restores; the older ones are kept away.
folder=$(setting SONDER_BACKUP_DIR)
find "${folder:-backups}" -maxdepth 1 -name 'sonder-*.tar' -mtime +6 -delete

running=$(docker compose ps --status running --services)
for service in db api worker web caddy; do
    grep -qx "$service" <<<"$running" || {
        echo "Not running: $service" >&2
        exit 1
    }
done

url=$(setting SONDER_HEARTBEAT_URL)
[[ -z $url ]] || curl --fail --silent --show-error --retry 3 --output /dev/null "$url"
