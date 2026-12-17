#!/usr/bin/env bash
# Daily disk check on the host (change keep-production-patched). From cron:
#   47 5 * * * /opt/hema-squire/deploy/check-disk.sh 2>&1 | logger -t check-disk
#
# The database lives in a Docker volume, so it writes to the filesystem that
# holds Docker's data, the same one the build cache grows on. When that
# filesystem fills, registrations fail and the replica stalls, so the alarm
# goes off well before: at 80 % of the 38 GB disk about 7 GB remain.
#
# A dead-man's switch like check-replica.sh, with a heartbeat of its own so an
# alarm names its cause: under the threshold pings DISK_HEARTBEAT_URL, at or
# over it pings its /fail, and a host or cron that is gone sends nothing, which
# the monitoring service reports by itself.
set -euo pipefail

cd "$(dirname "$0")/.."
threshold="${DISK_THRESHOLD_PERCENT:-80}"
target="${DOCKER_ROOT:-/var/lib/docker}"

url=$(awk -F= '/^DISK_HEARTBEAT_URL=/ {
  sub(/^[^=]*=/, ""); sub(/#.*/, ""); gsub(/[[:space:]]/, ""); print; exit
}' deploy/.env)
[ -n "$url" ] || { echo "DISK_HEARTBEAT_URL is empty" >&2; exit 2; }

fail() {
	echo "disk check failed: $1" >&2
	curl -fsS -m 10 --retry 3 -o /dev/null --data-raw "$1" "$url/fail" || true
	exit 1
}

# POSIX output keeps one line per filesystem whatever the device name's length;
# column 5 is the use percentage, column 4 the space left in 1K blocks.
out=$(df -P "$target" 2>&1) || true
line=$(awk 'NR == 2' <<<"$out")
used=$(awk '{ sub(/%/, "", $5); print $5 }' <<<"$line")
avail_kb=$(awk '{ print $4 }' <<<"$line")
[[ "$used" =~ ^[0-9]+$ && "$avail_kb" =~ ^[0-9]+$ ]] ||
	fail "cannot read disk use of $target: $out"

avail_gb=$((avail_kb / 1024 / 1024))
if [ "$used" -ge "$threshold" ]; then
	fail "disk ${used}% used, ${avail_gb} GB left (threshold ${threshold}%); docker system df shows what holds it"
fi

curl -fsS -m 10 --retry 3 -o /dev/null --data-raw "${used}% used" "$url"
echo "ok: disk ${used}% used, ${avail_gb} GB left"
