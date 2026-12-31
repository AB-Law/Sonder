#!/bin/sh
# Keeps encrypted copies of the backups away from the server, with restic.
# Run through Docker: docker compose run --rm offsite <command>
#   send <file in the backup folder>   copy it, then forget old copies
#   list                               show the copies
#   fetch [copy id]                    bring one back, the latest by default
set -eu

fail() {
    echo "$*" >&2
    exit 1
}

[ -n "${RESTIC_REPOSITORY:-}" ] && [ -n "${RESTIC_PASSWORD:-}" ] ||
    fail "Set RESTIC_REPOSITORY and RESTIC_PASSWORD in .env."

case "${1:-}" in
send)
    file="/backups/${2:?Say which file to send.}"
    [ -f "$file" ] || fail "There is no file $2 in the backup folder."
    status=0
    restic cat config >/dev/null || status=$?
    case $status in
    0) ;;
    10) restic init ;; # Nothing is there yet.
    *) exit "$status" ;;
    esac
    # One name for every copy, so that old ones are forgotten by age.
    restic backup --host sonder --stdin --stdin-filename sonder.tar <"$file"
    restic forget --host sonder --group-by host \
        --keep-within "${SONDER_BACKUP_DAYS:-30}d" --prune
    ;;
list)
    restic snapshots --host sonder
    ;;
fetch)
    name="sonder-fetched-$(date -u +%Y%m%d-%H%M%S).tar"
    trap 'rm -f "/backups/$name.part"' EXIT
    restic dump --host sonder "${2:-latest}" /sonder.tar >"/backups/$name.part"
    mv "/backups/$name.part" "/backups/$name"
    echo "Fetched: $name"
    ;;
*)
    fail "Say send <file>, list or fetch [copy id]."
    ;;
esac
