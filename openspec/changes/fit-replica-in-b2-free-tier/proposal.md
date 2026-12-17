## Why

Since 2026-11-01 19:21 UTC, a few hours after the replica went live, Backblaze B2 has answered every bucket listing from Litestream with `403 Transaction cap exceeded`. Litestream 0.5.16 at its default settings lists the bucket about 21 000 times a day. That rate was measured locally against a logging S3 server, using the production `litestream.yml`. B2 gives 2 500 listings (Class C) a day free, and the account's cap stops it there.

While the daemon ran, uploads still worked, but compaction and the 28-day retention never ran. The bucket has only grown since November, so the retention promise the data-retention and privacy texts rest on has not held. After the reboot of 2026-12-17, the daemon must list the bucket to learn its position, so replication now stops each day once the cap is spent. `check-replica.sh` reported the failure every morning from 2026-11-02 to 2026-12-17, and nobody saw it.

The owner chose to fit Litestream inside the free tier rather than raise the cap.

## What Changes

- **`deploy/litestream.yml`** compacts into a single level once an hour instead of the default three levels at 30 s, 5 min and 1 h, and checks L0 retention once an hour instead of every 15 s. Measured with a time-scaled run, that is about 160 listings a day, roughly 15× under the free allowance. Upload frequency is unchanged: every committed write still reaches the bucket within a second.
- **Restore granularity changes:** between hourly compactions, the replica holds individual transactions (L0). Older history is held at hourly steps (L1) plus the daily snapshot. A restore to "now" is unaffected.
- **The replica alarm must reach someone.** The healthchecks.io check behind `check-replica.sh`, and the new disk check from keep-production-patched, notify an address or app the owner actually reads, proven by a deliberate test failure.
- **Rollout and proof:** the config reaches the host. After the next daily cap reset, the replica catches up, compaction and retention run, the Class C count stays under the allowance on B2's own report, and a restore drill from the production replica passes on the new configuration.

Not in scope: raising the B2 cap, changing provider, changing the Litestream version.

## Capabilities

### New Capabilities
- `replica-operations`: the replica's running cost stays inside the storage provider's free request allowance, with its retention actually enforced, and its alarm reaches a person.

### Modified Capabilities
<!-- `deployment` lives in the open add-deployment change, not in openspec/specs/, so it cannot carry a delta; this change adds its own capability. -->

## Impact

**Deploy**: `deploy/litestream.yml`; `deploy/README` (file map line, drill log).

**Production host**: `git pull` and a restart of the `litestream` container. Nothing else restarts.

**Accounts (owner)**: healthchecks.io notification settings; B2 console, read only (Caps & Alerts usage report, and that files older than 28 days leave the bucket).

**Docs**: add-deployment task 3.1's open retention check and task 5.2 gain a pointer here.
