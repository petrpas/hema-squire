#!/usr/bin/env bash
# CPU load check on the host (add-deployment 5.2). From cron, every 15 minutes:
#   */15 * * * * /opt/hema-squire/deploy/check-load.sh 2>&1 | logger -t check-load
#
# Hetzner's console draws CPU graphs but sends no alerts, so the host checks
# itself. The machine idles: its 15-minute load average stays near 0.1 and
# reached 0.51 on a day with two deploys (sysstat, 2026-12-11..19). Sustained
# load above that, on a machine nobody is using, is what a miner or a spam
# relay looks like. One reading over the threshold is not an alarm; three in
# a row, about 45 minutes, are.
#
# A dead-man's switch like check-disk.sh, with a heartbeat of its own: a normal
# reading pings LOAD_HEARTBEAT_URL, the third high reading in a row pings its
# /fail, and a host or cron that is gone sends nothing, which the monitoring
# service reports by itself. Known limit: whoever holds root can make this
# script lie; it catches the blunt abuse, not a careful intruder.
set -euo pipefail

cd "$(dirname "$0")/.."
threshold="${LOAD_THRESHOLD:-1.5}"
strikes_needed="${LOAD_STRIKES:-3}"
state="${LOAD_STATE_FILE:-/var/tmp/check-load.strikes}"
loadavg="${LOADAVG_FILE:-/proc/loadavg}"

url=$(awk -F= '/^LOAD_HEARTBEAT_URL=/ {
  sub(/^[^=]*=/, ""); sub(/#.*/, ""); gsub(/[[:space:]]/, ""); print; exit
}' deploy/.env)
[ -n "$url" ] || { echo "LOAD_HEARTBEAT_URL is empty" >&2; exit 2; }

fail() {
	echo "load check failed: $1" >&2
	curl -fsS -m 10 --retry 3 -o /dev/null --data-raw "$1" "$url/fail" || true
	exit 1
}

read -r _ _ load15 _ < "$loadavg" || fail "cannot read $loadavg"
[[ "$load15" =~ ^[0-9]+(\.[0-9]+)?$ ]] || fail "cannot parse load from $loadavg: $load15"

strikes=0
[ -r "$state" ] && read -r strikes < "$state" || true
[[ "$strikes" =~ ^[0-9]+$ ]] || strikes=0

if awk -v l="$load15" -v t="$threshold" 'BEGIN { exit !(l > t) }'; then
	strikes=$((strikes + 1))
	echo "$strikes" > "$state"
	if [ "$strikes" -ge "$strikes_needed" ]; then
		fail "15-minute load ${load15} over ${threshold} for ${strikes} readings in a row; top -o %CPU shows what runs"
	fi
	# a high reading short of the alarm still proves the check is alive
	curl -fsS -m 10 --retry 3 -o /dev/null --data-raw "load ${load15}, high ${strikes}/${strikes_needed}" "$url"
	echo "high: 15-minute load ${load15} over ${threshold}, ${strikes}/${strikes_needed}"
	exit 0
fi

echo 0 > "$state"
curl -fsS -m 10 --retry 3 -o /dev/null --data-raw "load ${load15}" "$url"
echo "ok: 15-minute load ${load15}"
