## 1. Configuration

- [x] 1.1 Measure listings per day of the production config and of a time-scaled candidate,
      locally against a logging S3 server with the pinned 0.5.16 image (design Context table).
      Done 2026-12-17: about 21 000 a day with the defaults, and about 150 for one hourly level with
      an hourly L0-retention check
- [x] 1.2 Probe the new keys with invalid values against the pinned image: `levels[].interval` and
      `l0-retention-check-interval` both fail to parse at `1x`, and `interval: 0s` is refused by
      name, so both are read
- [x] 1.3 Restore from the candidate's replica locally: `integrity_check` ok, 18 of 18 rows
- [x] 1.4 `deploy/litestream.yml`: add `levels: [{interval: 1h}]` and
      `l0-retention-check-interval: 1h` with a comment giving the B2 Class C allowance, the
      measured rates, and why one level suffices (design D1–D3)
- [x] 1.5 `deploy/README`: the `litestream.yml` line in the file map names the hourly
      compaction and the reason; add-deployment tasks 3.1 and 5.2 get a one-line pointer to this
      change

## 2. Alarm delivery (owner)

- [x] 2.1 In healthchecks.io, point the replica check, and the disk check when it exists, at a
      channel the owner reads.
      Finding 2026-12-17: the channel works, the e-mail did arrive, and the owner did not notice it.
      healthchecks.io notifies once, when a check goes down, and is silent while it stays down, so
      46 red days produced a single message. The fix is daily reminders while any check is down
      (Account Settings → Email Reports), so one missed mail is not the end of it.
      Done 2026-12-17 (owner): Telegram is enabled on the replica check and daily reminders are
      on. The disk check joins it when keep-production-patched 5.4 creates it
- [x] 2.2 Ping the replica check's `/fail` on purpose; the owner confirms the notification arrived.
      Then let the next real run, or a manual `check-replica.sh`, turn it green again.
      Done 2026-12-17 with a Telegram integration added for the purpose; its test message
      arrived. The WhatsApp integration's test failed with "Monthly message limit exceeded":
      WhatsApp and SMS share a small monthly quota on the free plan, so they are not the alarm
      channel. Telegram and e-mail have no such quota

## 3. Rollout (each host step on the owner's go-ahead)

- [x] 3.1 Push (owner). On the host: `git pull --ff-only`, then restart the `litestream` service
      only.
      Done 2026-12-17 20:41 UTC: owner pushed `545e645`; the host pulled it and only `litestream`
      restarted (`app` and `web` kept running). The daemon starts a level-1 monitor at 1h and the
      L0 retention monitor at 1h, with no L2/L3 monitors. Listings are still refused, as expected
      before the 00:00 UTC cap reset
- [x] 3.2 After the next 00:00 UTC cap reset: `replica sync` lines with `txid.replica` equal to
      `txid.db`, a `compaction complete level=1` line within the hour, `l0 retention enforced` with
      the November backlog deleted, no `Transaction cap` line, and `check-replica.sh` answering `ok`.
      Read 2026-12-18 17:05 UTC. No `Transaction cap` since 00:00 UTC (the last at 2026-12-17
      23:55). Level-1 compaction hourly from 00:00:01 (`compaction complete level=1`), L0
      retention deleting the compacted L0 files each hour (24 at the first run), one L0 file left.
      `replica sync` at 17:05 with txid.replica = txid.db = 0x6fc. `check-replica.sh` at 05:17:
      `ok: replica at 00000000000006c2, database was at 00000000000006c2`, the first ok since
      2026-11-01. One error: `compaction failed level=9 error="invalid argument"` at 00:00:00.2,
      the moment of the reset; the snapshot then completed at 02:00:39 when the nightly Docker
      upgrade restarted the container (the 24 h level-9 monitor restarts with it). Watch the
      next level-9 run.
      2026-12-19: the next run passed on its own, `snapshot complete … txid=0000000000000709` at
      00:00:03 UTC, with no error since; check-replica ok at 05:17; the window moved a day (L1
      from 11-21, L9 from 11-22), so pruning runs daily.
      `litestream ltx -level 1|9`: L1 32 files from 2026-11-20 00:00, L9 21 snapshots from
      2026-11-21 00:00 — the backlog older than the 28-day window is already gone; compaction had
      run on days the cap allowed it early enough
      **Corrected 2026-12-18 evening:** that held for L1 and L9 only. L2 (25 files from 2026-11-18
      00:05 to 2026-12-17 00:05) and L3 (24 files, 2026-11-18 01:00 to 2026-12-17 01:00) are still
      in the bucket: the new `levels:` list has no L2 or L3 monitor, so nothing compacts or
      deletes them any more. See 3.7
- [x] 3.3 A full day later: B2 Caps & Alerts shows Class C for that day well under 2 500 (owner
      reads the console)
      2026-12-19, owner in Caps & Alerts: `Today: 65 (2,500 max per day)` at about 11:40 UTC, so
      about 135 for a whole day on this pace, in line with the ~150 measured in the design and some
      18× under the cap. Read on 12-19 instead of 12-18: 12-18 carried the two restores and
      the level listings of 3.4 and 3.7, and 12-19 is the first day with nothing but Litestream
- [x] 3.4 Restore drill from the production replica on the workstation with the password-manager
      `.env`; record it in `deploy/README`'s drill log
      Done 2026-12-18 19:05 UTC on the production host instead, on the owner's go-ahead: the host
      holds the keys, and the point was the new single-level layout (hourly L1 + daily L9), not
      the password-manager copy, which the 2026-11-01 drill already proved. `restore.sh` into a
      temp dir (6 s, Litestream's post-restore integrity check passed); the copy against the live
      database: integrity ok, 0 FK errors, alembic f3a9c1e7b5d2 on both, 41 tables and 21 434
      rows on both, 10 tournaments and 62 registrations on both. Temp dir removed. Logged in
      `deploy/README`
- [x] 3.5 About two days after 3.2: the bucket holds no file older than 28 days and no hidden
      versions of the deleted backlog (closes add-deployment 3.1's open check as well).
      2026-12-18: Litestream's own listing already shows nothing older than the window (3.2).
      Hidden versions are not visible to Litestream: still to be read in the B2 console (bucket →
      show file versions) or with the b2 CLI
      2026-12-18 evening, owner in the console: lifecycle is `Keep only the last version of the
      file`; bucket 70.4 MB; `hema-squire/` holds 0000 (7.8 MB), 0001 (7.4 MB), 0002 (1.9 MB, last
      upload 12-17 01:05), 0003 (1.9 MB, 12-17 02:00), 0009 (51.3 MB). Versions not yet shown.
      Not passed while 0002 and 0003 hold files past the window (3.7)
      Done 2026-12-20 08:01 UTC: `aws s3api list-object-versions --prefix hema-squire/` from the
      host (aws-cli image, `deploy/.env` keys). 0002 and 0003 hold nothing at all, neither
      versions nor hide markers, so the lifecycle rule has purged the deleted backlog. Visible:
      L0 1 file, L1 35 from 2026-11-22 00:00, L9 21 snapshots from 2026-11-24 00:00. Hidden:
      29 L0 files from the hourly retention, plus the L1 file of 11-21 and the L9 snapshot of
      11-22 that Litestream hid at 00:00 today, right at the 28-day mark.
      Accepted slack (owner, 2026-12-20): the restorable window is 28 days, as the privacy notice
      says, but raw bytes can outlive it by about two days. Litestream prunes once a day, so an L1
      file can reach ~29 days, and B2 deletes a hidden version on its next daily lifecycle pass.
      Worst case is about 30 days in the bucket, none of it restorable. The owner judged two days
      not worth tightening retention or rewording the notice for
- [x] 3.7 Delete the orphaned `hema-squire/0002/` and `hema-squire/0003/` from the bucket: no
      configured level reads or prunes them, and their oldest files are past 28 days, so they
      break the retention the privacy notice states. Restore needs only L9 + L1 + L0 (the latest
      snapshot is at 0x6c2 and L1 reaches the head), so after the delete a restore into a temp
      dir must still match the live database as in 3.4
      Done 2026-12-18: the owner deleted both directories in the B2 console. Litestream then lists
      L0 1, L1 33, L2 0, L3 0, L9 21 files, and logs no error. Restore at 19:40 UTC into a temp
      dir: post-restore integrity check passed; against live, integrity ok, 0 FK errors, alembic
      f3a9c1e7b5d2, 41 tables and 21 434 rows on both. Temp dir removed. Their hidden versions
      go with the lifecycle rule's next pass, which 3.5 reads
- [x] 3.6 Then close keep-production-patched 5.5, whose only failed criterion was Litestream
