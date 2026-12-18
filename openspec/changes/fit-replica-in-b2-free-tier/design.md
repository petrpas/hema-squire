## Context

Production state, 2026-12-17: Litestream 0.5.16 replicates to B2 `eu-central-003`. B2 refuses
ListObjectsV2 with `403 Transaction cap exceeded`. The first refusal is logged at 2026-11-01 19:21
UTC, and the `litestream` container logged 14 307 of them in its last 72 hours. B2's free tier
allows 2 500 Class C transactions a day, listings among them, and the account's cap is at the free
level. Uploads (Class A) are free and uncapped.

What the daemon lists, from the v0.5.16 source (`store.go`, `compaction_level.go`, `db.go`,
`replica.go`):

- **Compaction monitors.** `DefaultCompactionLevels` is L1 every 30 s, L2 every 5 min and L3 every
  hour, plus a snapshot pseudo-level (L9) every 24 h. Every tick calls `CompactDB`, which reads
  the newest file info of the source and destination levels before it decides there is nothing to
  do.
- **L0 retention.** A ticker every `l0-retention-check-interval`, 15 s by default, lists L1 and L0.
  The same enforcement also runs after each L1 compaction.
- **Validation.** Every `validation.interval` (6 h in our file), one listing per level.
- **Position at start.** The replica learns its position by listing L0 when its cached position is
  zero, that is at start and after any sync error. This is why a restart halts replication while
  the cap is spent.

Measured locally on 2026-12-17: the pinned image, the production `litestream.yml` (plus
`force-path-style` for the test server), a moto S3 server logging every request, and one write a
minute:

| Config | Run | Listings | Per day | By prefix |
|---|---|---|---|---|
| production (defaults) | 593 s | 147 | ~21 000 | L0 77, L1 61, L2/L3/L9 3 each |
| candidate, time-scaled ×60 (L1 1 min, check 1 min) | 405 s | 37 | ~5–6 per tick → ~150 at 1 h | L0 20, L1 14, L9 3 |

The scaled run issued no L2 or L3 listings, so a configured `levels:` list replaces the defaults.
The upstream source comment, "only includes L1 through the last non-snapshot level", says the same.
The run also made no download (GET) during compaction, so compaction reads local L0 files and does
not spend Class B. The logs show `l0 retention enforced deleted_count=2` after each compaction.

## Goals / Non-Goals

**Goals:** listings well inside 2 500 a day with room for a restore; retention that runs; no
change to upload frequency or the data-loss bound; an alarm someone receives.

**Non-Goals:** raising the B2 cap (owner chose against it); another provider; a Litestream
version change; per-transaction point-in-time restore of anything older than an hour.

## Decisions

### D1. One compaction level, hourly

```yaml
levels:
  - interval: 1h
l0-retention-check-interval: 1h
```

At about 5–6 listings per hourly tick, plus the daily snapshot and 4 validation passes over 3
levels, the total is roughly 160 a day, about 15× under the allowance. A restore lists 2–3
levels, a few calls, so a restore on a bad day still fits.

L2 and L3 exist to keep the number of files a restore must read small when L1 holds thousands of
30-second files. Hourly L1 makes at most 24 files a day. Retention trims them to the window, about
670 files, which is one listing page. The extra levels buy nothing at this size, and each one costs
a listing per tick.

*Alternatives:* keep three levels with longer intervals (more listings for no restore benefit);
L1 every 15 min (about 4× the listings, still fine, but hourly is enough at about 37 writes a day);
raise the cap (owner's choice: no).

### D2. `l0-retention` stays at its default (5 min)

Retention deletes only L0 files already folded into L1 and older than 5 minutes, so the
uncompacted hour is always kept whole. The scaled run confirms it: retention deleted exactly the
files the preceding compaction covered. Only the check interval drives the listing count, so the
retention age does not need to change.

### D3. Upload path untouched

`sync-interval: 1s` stays. Every commit's L0 file is still uploaded within a second, with free PUTs.
The spec's "seconds of loss" bound does not move. What changes is how quickly a restore's history
collapses into fewer files, and that is invisible at this size.

### D4. Backlog since November

L1 compaction has never succeeded, so production holds every L0 file since 2026-11-01. The
container has reached `txid` 0x6be, which is at most about 1 700 files, two listing pages. The
first hourly compaction folds them into L1 from the local copies; the scaled run made no download,
so no Class B is spent. The following retention pass deletes them, and deletes are Class A, free.
The bucket's "Keep only the last version" lifecycle (add-deployment 3.1) then removes the hidden
versions after a day. Whether files older than 28 days are really gone is checked on the bucket
after rollout.

### D5. Alarm delivery is an owner task with a proof

The heartbeat services are the owner's accounts. The task is to point both checks
(`REPLICA_HEARTBEAT_URL` and keep-production-patched's `DISK_HEARTBEAT_URL`) at a channel the owner
reads, then ping `/fail` on purpose and see the notification arrive.

## Risks / Trade-offs

- [The hourly granularity hides a transaction older than an hour that someone wants back] →
  Restores in this project have been "whole database to now" (task 5.1). Per-transaction history
  for the last hour remains.
- [Real B2 lists more than moto, for example by paging] → Verified after rollout against B2's own
  daily transaction report (Caps & Alerts). The design has a 15× margin.
- [The cap is spent today, so a restart before the reset changes nothing] → Expected. The config
  goes live at any time, and replication resumes at the next reset, 00:00 UTC.
- [A config key silently ignored] → Both new keys were probed against the pinned image with
  invalid values (`1x` → `yaml: unmarshal errors`; `interval: 0s` →
  `levels[0].interval: compaction interval must be greater than 0`), so both are read.

## Migration Plan

1. Commit the config. The owner pushes.
2. On the host, with the owner's go-ahead: `git pull --ff-only` and
   `docker compose -f deploy/docker-compose.yml restart litestream` (the file is bind-mounted, so
   nothing else restarts).
3. After the next 00:00 UTC reset: `replica sync` lines with `txid.replica = txid.db`, a
   `compaction complete level=1` line, `l0 retention enforced`, `check-replica.sh` answering `ok`,
   and B2's report under the allowance for the whole day.
4. A restore drill from the production replica on the workstation with the password-manager
   `.env`, recorded in `deploy/README`.

Removing a level leaves its directory behind: Litestream compacts and prunes only the levels its
configuration names, so the old L2 and L3 files stay in the bucket, past the retention window,
until someone deletes them (found 2026-12-18, task 3.7). Any later change that drops a level
deletes that level's directory as part of its rollout.

Rollback: revert `litestream.yml` and restart the container. The replica format does not change,
because levels are directories of LTX files that any configuration can read.
