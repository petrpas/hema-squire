## 1. Host patch policy in the repository

- [x] 1.1 `deploy/cloud-init.yaml`: `write_files` for
      `/etc/apt/apt.conf.d/52squire-unattended` (`Origins-Pattern` with
      `origin=Docker,archive=${distro_codename}`, `Automatic-Reboot "true"`,
      `Automatic-Reboot-Time "02:30"`) and
      `/etc/systemd/system/apt-daily-upgrade.timer.d/override.conf` (`OnCalendar=` reset, then
      `*-*-* 02:00`, `RandomizedDelaySec=0`); `systemctl daemon-reload` in `runcmd` after Docker is
      installed. Comment each with why (design D1–D3). `cloud-init schema --config-file` must still
      report the file valid.
      Done; `cloud-init schema` (26.2 on Ubuntu 24.04, in a throwaway container) reports it valid.
      `runcmd` also restarts the timer so the drop-in takes effect on first boot
- [x] 1.2 `deploy/README`: add the two files to the file map's description of `cloud-init.yaml`,
      and a line saying the live host carries the same two files, written by hand, and is not
      edited apart from the repository

## 2. Disk headroom

- [x] 2.1 On the host, read-only: check that `docker builder prune --max-used-space` keeps the most
      recently used records and frees the rest (`--help` plus `docker buildx du` before and after
      a dry comparison). Record the size of one build's cache to confirm the 5 GB ceiling (D5).
      Done 2026-12-17, read-only: Buildx 0.38.1 offers `--max-used-space` ("maximum amount of
      disk space allowed to keep for cache"). Of the 16.76 GB in 387 records, the build of that
      afternoon touched 28 records worth 1.52 GB, so 5 GB holds about three builds. The
      keep-most-recent behaviour itself is observed in 5.7, not assumed
- [x] 2.2 `deploy/deploy.sh`: after the healthcheck passes, `docker builder prune -f
      --max-used-space 5GB` beside `docker image prune -f`, with a comment that a failed deploy
      keeps its cache for the retry
- [x] 2.3 New `deploy/check-disk.sh` on the pattern of `check-replica.sh`: reads `.env` for
      `DISK_HEARTBEAT_URL`, measures use of the filesystem holding `/var/lib/docker`, pings the
      URL under 80 % and `/fail` at or above it, and exits non-zero without a URL. Exercise it with
      a stubbed `df` for under, over and missing URL.
      Done: under (58 %) pings the URL and exits 0; at 80 % and on a `df` error it pings `/fail`
      with the reason and exits 1; an empty URL exits 2 without pinging. `df -P /var/lib/docker`
      works for `squire` on the host although the directory is `root` 710. Cron at 05:47 UTC,
      half an hour after `check-replica.sh`
- [x] 2.4 `deploy/.env.example`: `DISK_HEARTBEAT_URL=` beside `REPLICA_HEARTBEAT_URL`, with the same
      warning that whoever knows it can silence the alarm; `deploy/README` file map gains
      `check-disk.sh`

## 3. Weekly dependency audit

- [x] 3.1 New `.github/workflows/audit-weekly.yml`: `schedule` Monday 05:00 UTC and
      `workflow_dispatch`. A `runtime` job that fails: `uv export --frozen --no-dev
      --no-emit-project --format requirements-txt -o runtime.txt`, then `uv run pip-audit -r
      runtime.txt --require-hashes --disable-pip`; `npm ci` and `npm audit --omit=dev`. A `full`
      job with `continue-on-error`: `uv run pip-audit` and `npm audit`. A header comment explaining
      why runtime fails and dev only reports, and where an `--ignore-vuln` goes with its reason and
      recheck date (design D7)
- [x] 3.2 Confirm locally that the runtime export excludes dev-only packages (no `virtualenv`,
      `werkzeug`, `pytest` in `runtime.txt`) and that `pip-audit --disable-pip` accepts it.
      Done: 72 pinned packages, none of the dev-only ones; pip-audit reads it and exits 1 on the
      runtime findings (pillow, pydantic-ai-slim, httpx2/httpcore2, pyasn1, urllib3, oauthlib,
      opentelemetry-api, dnspython, cryptography, certifi). `npm audit --omit=dev` exits 1 on
      dompurify, i18next and react-router. So 6.1 is expected red on both halves

## 4. Update routine and Litestream rule

- [x] 4.1 `deploy/README`: a "Patching" section stating what patches each layer (design Context
      table, corrected), the routine on a red audit and the quarterly refresh (D8), the
      Litestream three-part rule (D9), and the 60-day scheduled-workflow note (D7)
- [x] 4.2 `openspec/changes/add-deployment/design.md` Decision 5: rewrite the
      `unattended-upgrades` and "image versions are bumped at deploy time" sentences as design D10
      says, pointing at this change
- [x] 4.3 Owner: a recurring calendar entry for the quarterly refresh (first week of January, April,
      July, October). Created by the owner 2026-12-17

## 5. Rollout on the production host (each step on the owner's go-ahead)

- [x] 5.1 Write the two files from 1.1 on the host, `systemctl daemon-reload`, and confirm
      `systemctl list-timers apt-daily-upgrade.timer` shows 02:00 UTC.
      Done 2026-12-17 ~19:40 UTC on the owner's go-ahead: both files are byte for byte the
      `cloud-init.yaml` content, `apt-config dump` reads the pattern and both reboot settings, and
      the timer's next run is Fri 2026-12-18 02:00:00 UTC
- [x] 5.2 `sudo unattended-upgrade --dry-run --debug`: the Docker origin is listed as allowed and
      the Docker packages that are behind are selected. If `archive=` does not match, change the
      pattern in 1.1 as well and repeat.
      Done: "Allowed origins are: ... origin=Docker,archive=resolute"; the run would upgrade
      containerd.io, docker-ce, docker-ce-cli, docker-ce-rootless-extras, docker-buildx-plugin,
      docker-compose-plugin and docker-model-plugin, and no Ubuntu package (no security update
      pending; resolute-updates is outside the stock origins, as before). `archive=` matches.
      Consequence: the first real run, 2026-12-18 02:00 UTC, upgrades Docker, and
      `/var/run/reboot-required` has stood since August, so the host is expected to reboot at
      02:30 UTC (03:30 Prague). No tournament opens registration that night (one opened
      2026-12-16, without a time)
- [x] 5.3 One-off `docker builder prune -f --max-used-space 5GB`; record `docker system df` and
      `df -h /` before and after.
      Done 2026-12-17 on the owner's go-ahead: build cache 16.76 GB in 387 records → 5.97 GB in
      118 (10.79 GB reclaimed; the ceiling is approximate, ~6 GB kept for a 5 GB cap), disk
      58 % → 30 % (21 GB → 11 GB used of 38 GB)
- [x] 5.4 Add `DISK_HEARTBEAT_URL` to the server's `deploy/.env` (and the password-manager copy),
      create the check on healthchecks.io with a one-day period, install the `check-disk.sh` line in
      the `squire` crontab, run it once by hand and see the ping arrive
      Done 2026-12-18: the owner created the check (period 1 day, grace 2 h, Telegram) and wrote the
      URL into `deploy/.env` through a hidden prompt; the crontab carries
      `47 5 * * * … check-disk.sh 2>&1 | logger -t check-disk` beside the replica line. A run by
      hand at 19:03:24 UTC logged `ok: disk 30% used, 25 GB left`.
- [x] 5.5 Manual reboot outside any registration window. Afterwards: `uname -r` reports the newest
      installed kernel, `/var/run/reboot-required` is gone, `/api/health` is ok, all three containers
      are up, and a `replica sync` line shows Litestream following.
      Rebooted by hand 2026-12-17 19:24:02 UTC on the owner's word (they preferred seeing it now to
      02:30). Up at 19:24:12, `/api/health` ok 37 s after the command. `uname -r` is
      `7.0.0-48-generic`, `/var/run/reboot-required` gone, host glibc 2.43-2ubuntu2.8, all three
      containers up and `app` healthy. **Not passed: Litestream.** It cannot list the bucket:
      B2 answers `403 Transaction cap exceeded` to every ListObjectsV2. This is not caused by the
      reboot. The cap was first hit 2026-11-01 19:21, hours after the replica went live, and
      `check-replica.sh` has reported "replica cannot be listed" every day since 2026-11-02.
      Before the reboot, uploads still went through (`txid.replica` equal to `txid.db` at 19:24:02)
      because a running daemon already knows its position, but compaction and retention
      enforcement have failed throughout. After the restart the daemon must list to learn its
      position, so replication is halted until the daily cap resets. Left open; the finding needs
      its own change
      Closed 2026-12-19 through fit-replica-in-b2-free-tier: after its config went live, the first
      cap reset brought `txid.replica` = `txid.db` with no cap error (its 3.2), Class C runs
      ~135 a day (3.3), and a restore from the new layout matched live (3.4, 3.7). Every
      criterion of this task now holds
- [x] 5.6 The next morning after the first automatic run: read
      `/var/log/unattended-upgrades/unattended-upgrades.log` (with sudo) for the Docker packages and
      check that the containers restarted cleanly.
      2026-12-18: the 02:00 UTC run upgraded containerd.io, docker-ce, -cli, -rootless-extras and
      the buildx, compose and model plugins (02:00:14 → `All upgrades installed` 02:01:00).
      Engine 29.10.2, containerd 2.4.3. All three containers came back on their own around
      02:00:38 (app healthy); no reboot was required, so none happened; the site answers
- [x] 5.7 Deploy once with the new `deploy.sh`, then deploy again; the cache stays under the
      ceiling and the second build reuses the `npm ci` and `uv sync` layers.
      2026-12-17 21:36 UTC, 4a345b1 with the library upgrades: first deploy 1 m 37 s (app healthy
      after 12 s), second 5 s with every build step CACHED. Cache 6.09 GB / 104 records after
      the first, 6.04 GB after the second (prune keeps ~5 GB of reclaimable plus what images
      use); disk stays at 30 %. The running app reports anthropic 2.22.0, Pillow 13.0.0,
      cryptography 51.0.1, pydantic-ai 2.82.0, oauthlib 4.0.1

## 6. First audit run

- [x] 6.1 Run `audit-weekly.yml` by `workflow_dispatch` and read it. It is expected to fail on the
      runtime findings known on 2026-12-17; confirm the failure mail reaches the owner.
      Run 50153828482, 2026-12-17, dispatched with the owner's go-ahead: `runtime` failed in both
      the backend and the frontend step (the frontend ran after the backend failed, as designed),
      and `full` reported its findings without failing the run. Whether GitHub's failure mail
      arrived is for the owner to confirm
      Confirmed 2026-12-18: "Run failed: Weekly dependency audit - main (545e645)" reached the
      owner's inbox at 21:47 CET, a minute after the run. The mail lists `full` as failed too:
      job-level `continue-on-error` keeps a job's own failure from failing the run, not from
      showing. With the runtime findings fixed since, a run where only `full` finds something
      ends green and sends no mail, as designed
- [x] 6.2 Owner decides when the first routine run (the library upgrades) starts. It is its own work
      and not a task of this change.
      Started the same evening on the owner's word: backend 87fdfe1 (patch/minor), 047f345
      (pydantic-ai 2.82 + anthropic 2.x), 37d3fca (Pillow 13), f589df6 (cryptography 51), c929ac0
      (oauthlib 4); frontend 4bd42b8 (dompurify, react-router), b49df0e (i18next 26). Runtime audits
      of both halves are clean afterwards. Development tooling (vite 6 → 7+, vitest 2 → 5) is left
      for the quarterly refresh: its critical finding needs a dev server exposed to the network,
      and ours listens on localhost only
