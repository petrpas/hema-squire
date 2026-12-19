#!/usr/bin/env bash
# Lists the registration openings of published, uncancelled tournaments in the
# next 14 days, read-only, so a deploy or a manual restart can be placed away
# from them (README, Deploy windows). Run on the host from /opt/hema-squire.
# Times are wall-clock in each tournament's own zone; no time means midnight.
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose -f deploy/docker-compose.yml exec -T app python - <<'PY'
import sqlite3
from datetime import date, timedelta

c = sqlite3.connect("file:/data/hema_squire.sqlite?mode=ro", uri=True)
today = date.today()
rows = c.execute(
    "select registration_opens, coalesce(registration_opens_time, '00:00'), timezone, slug"
    " from tournaments where published_at is not null and cancelled_at is null"
    " and registration_opens between ? and ? order by 1, 2",
    (today.isoformat(), (today + timedelta(days=14)).isoformat()),
).fetchall()
for r in rows:
    print(*r)
print(f"{len(rows)} opening(s) in the next 14 days")
PY
