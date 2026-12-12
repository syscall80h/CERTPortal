#!/bin/sh
# Database backups for CERTPortal, run in the `backup` service (postgres client tools).
#   backup.sh loop   dump every day at BACKUP_TIME, keep BACKUP_RETENTION_DAYS days (service command)
#   backup.sh once   dump now and print the file name (used by `./certportal backup`)
set -eu

BACKUP_DIR=/backups
BACKUP_TIME="${BACKUP_TIME:-02:30}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"

dump() {
    name="certportal-$(date +%Y%m%d-%H%M%S).dump"
    # Write under a temporary name so a failed dump never looks like a good one.
    # Each step is checked: `set -e` does not apply inside `if file=$(dump)`.
    pg_dump -h db -U certportal -d certportal -Fc -f "$BACKUP_DIR/.$name.partial" || { rm -f "$BACKUP_DIR/.$name.partial"; return 1; }
    chmod 600 "$BACKUP_DIR/.$name.partial" || return 1
    mv "$BACKUP_DIR/.$name.partial" "$BACKUP_DIR/$name" || return 1
    echo "$name"
}

prune() {
    if [ "$BACKUP_RETENTION_DAYS" -gt 0 ]; then
        find "$BACKUP_DIR" -maxdepth 1 -name 'certportal-*.dump' -mtime +"$((BACKUP_RETENTION_DAYS - 1))" -print -delete
    fi
    find "$BACKUP_DIR" -maxdepth 1 -name '.certportal-*.partial' -mmin +360 -delete
}

seconds_until_next_run() {
    now=$(date +%s)
    next=$(date -d "$(date +%Y-%m-%d) $BACKUP_TIME" +%s)
    [ "$next" -gt "$now" ] || next=$((next + 86400))
    echo $((next - now))
}

case "${1:-loop}" in
    once)
        dump
        ;;
    loop)
        echo "Daily backup at $BACKUP_TIME (${TZ:-UTC}), keeping $BACKUP_RETENTION_DAYS days in deploy/backups."
        while true; do
            sleep "$(seconds_until_next_run)"
            if file=$(dump); then
                echo "$(date -Iseconds) backup written: $file"
                prune
            else
                echo "$(date -Iseconds) BACKUP FAILED" >&2
            fi
        done
        ;;
    *)
        echo "usage: backup.sh once|loop" >&2
        exit 2
        ;;
esac
