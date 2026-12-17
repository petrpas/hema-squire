## Context

The production stack has five layers that receive security fixes by different routes. A read-only
inspection of the host on 2026-12-17 established where each one actually stands:

| Layer | What updates it today | Takes effect? |
|---|---|---|
| Host OS (Ubuntu 26.04) | `unattended-upgrades`, daily, distribution + security origins | **No** for kernel and libc: no reboot since 2026-08-23, running `7.0.0-29` with `7.0.0-48` installed, 21 packages listed in `/var/run/reboot-required.pkgs`. `Automatic-Reboot` is unset (default false) |
| Container runtime | Nothing. `get.docker.com` installed it from `download.docker.com`, which is outside `Allowed-Origins` | Runs 29.9.2 (raised by hand from 29.7.2 at some point); 29.10.2 available; `containerd.io` behind too |
| Base images | BuildKit resolves `python:3.14-slim`, `node:22-slim`, `caddy:2-alpine`, `uv:latest` against the registry on every build | **Yes.** The `deploy-app` built on 2026-12-17 carries Python 3.14.11 with OpenSSL dated 2026-12-01; `deploy-web` carries Caddy 2.11.9, the same as a fresh pull |
| Application libraries | Nothing. `uv.lock` and `package-lock.json` pin them; `ci.yml`'s `audit` job reports on push with `continue-on-error`, and nothing reads it | 44 backend findings (14 packages, about 10 of them runtime) and 17 frontend findings (3 shipped to the browser) |
| Replication | Pinned `litestream:0.5.16`, on purpose | n/a: version moves are deliberate |

One more finding came out of the same inspection. `docker system df` reports 16.8 GB of BuildKit
cache, all of it reclaimable, on a 38 GB disk that is 58 % used. `deploy.sh` runs
`docker image prune -f`, which removes dangling images and does not touch the build cache. The
database at `/data/hema_squire.sqlite` lives in a Docker volume on the same disk.

The host clock is `Etc/UTC`. `apt-daily-upgrade.timer` runs at 06:00 UTC plus a random delay of up
to 60 minutes. The `squire` crontab runs `check-replica.sh` at 05:17 UTC. Docker's apt repository
publishes `Origin: Docker`, `Label: Docker CE`, `Suite: resolute`. Buildx is 0.38.1, whose
`docker builder prune` takes `--max-used-space`, `--reserved-space` and `--min-free-space`.

Owner decisions (2026-12-17): R-a, an automatic night reboot; D-a, Docker in unattended-upgrades;
A-a, a weekly Actions audit; U-a, targeted upgrades plus a quarterly refresh.

## Goals / Non-Goals

**Goals:**
- Every installed host fix is running within about a day, unattended.
- The container runtime is patched by the same mechanism as the OS.
- The disk cannot fill from deploys, and fills from anything else loudly.
- A vulnerable runtime dependency reaches the owner's inbox within a week of its advisory.
- A written, repeatable routine for acting on that notice.
- A rebuilt host inherits all of the above from `cloud-init.yaml`.

**Non-Goals:**
- Doing the library upgrades now. The first run of the routine is a separate piece of work, done
  after this change lands.
- Dependabot or Renovate. Both deliver through pull requests, and this phase commits straight to
  `main`.
- Pinning base images by digest.
- Ubuntu Livepatch.
- Making the audit block CI.

## Decisions

### D1. Reboot only when required, at 02:30 UTC

`Unattended-Upgrade::Automatic-Reboot "true"` with `Automatic-Reboot-Time "02:30"`. The reboot
happens only when `/var/run/reboot-required` exists, so most nights nothing happens. 02:30 UTC is
03:30 in Prague in winter and 04:30 in summer. Both fall in the quietest hours for a Czech
audience, and the second is still before `check-replica.sh` at 05:17. The host stays on UTC:
changing its zone to Prague would also shift the replica cron and every log timestamp, which is a
larger change than the reboot time is worth.

A reboot costs about a minute. It loses nothing: Docker is enabled at boot and every service is
`restart: unless-stopped`, which add-deployment 4.1 verified. SQLite in WAL mode survives an abrupt
stop. The mail outbox is a table, so a message mid-send is retried. Litestream resumes from the
WAL.

*Alternatives:* a monthly manual reboot, which is what effectively happened, and failed; a reboot
every night, which costs a minute of downtime even when nothing changed; Livepatch, which covers
the kernel only, not libc or the 20 other packages, and needs an Ubuntu Pro token on the host.

### D2. The upgrade run moves to 02:00 UTC, with no random delay

A drop-in for `apt-daily-upgrade.timer` sets `OnCalendar=*-*-* 02:00` with
`RandomizedDelaySec=0`. With the default timer at 06:00–07:00 UTC, a Docker upgrade would restart
the containers at around 07:30–08:00 in Prague, in the morning, and a kernel installed then would
wait almost a whole day for its 02:30 reboot. At 02:00 the restart lands at night, and a run that
needs a reboot gets it half an hour later.

`apt-daily.timer`, which refreshes the package lists twice a day at random times, is left alone.
The 02:00 run therefore works from lists up to about half a day old, which is why the spec says
"within about a day".

### D3. Docker's origin is added by pattern

`Unattended-Upgrade::Origins-Pattern { "origin=Docker,archive=${distro_codename}"; };` is added in
a separate `apt.conf.d` file. It extends the stock `Allowed-Origins`, not replacing it, since
unattended-upgrades takes the union of both lists. The match uses `archive` because Docker's Release
file carries `Suite: resolute` and no `Codename`. This covers `docker-ce`, `docker-ce-cli`,
`containerd.io`, `docker-compose-plugin` and `docker-buildx-plugin`, all from that origin. The
pattern is checked with `unattended-upgrade --dry-run --debug` on the host before it is trusted.

The upgrade restarts `docker.service`, so the containers stop and start again, a few seconds of
downtime at 02:00. `live-restore` would avoid that, but it does not survive the runtime upgrades it
would be used for, and it is a daemon behaviour change of its own. Not adopted.

### D4. Host policy lives in `cloud-init.yaml` and is applied to the live host by hand

Both files from D1–D3 are written by `cloud-init.yaml` (`write_files`), followed by a
`systemctl daemon-reload` in `runcmd`. cloud-init runs only when a host is created, so the running
host gets the same two files by hand, and a task records their content as applied. A drift between
the repository and the host is possible only through hand edits on the host, and the README says
not to make them.

### D5. Build cache capped at 5 GB after each healthy deploy

`deploy.sh` runs `docker builder prune -f --max-used-space 5GB` after the healthcheck passes, next
to the existing `docker image prune -f`. It runs after the healthcheck because a failed deploy
should keep its cache for the retry. The ceiling keeps the most recently used layers, so the
`npm ci` and `uv sync` layers of the last build stay cached and an ordinary deploy does not get
slower. One build of both targets touched 1.5 GB of cache on 2026-12-17, so the ceiling holds about three builds. The flag's semantics are checked on
the host's Buildx before the line is committed.

*Alternatives:* `--all` with no ceiling, which rebuilds both dependency layers from nothing on
every deploy; BuildKit's daemon-side GC policy in `daemon.json`, which would also work but is
configuration outside the repository, applied by hand to a file that cloud-init does not write
today.

### D6. A separate daily disk check, with its own heartbeat

`deploy/check-disk.sh` runs from the `squire` crontab at 05:47 UTC, pings `DISK_HEARTBEAT_URL` when the
filesystem holding Docker's data is under 80 % used, and pings its `/fail` endpoint above that. A
day without a ping alarms by itself, as with `check-replica.sh`. It has its own heartbeat rather
than sharing the replica's because a red heartbeat should name its cause; one shared URL would make
every disk alarm look like a replication failure. 80 % of 38 GB leaves about 7 GB, days to weeks
of ordinary growth, for someone to act.

### D7. Weekly audit: runtime fails, development reports

New `.github/workflows/audit-weekly.yml`, `schedule: cron: "0 5 * * 1"` (Monday 05:00 UTC) plus
`workflow_dispatch`:

- **Backend runtime:** `uv export --frozen --no-dev --no-emit-project --format requirements-txt`
  produces the exact runtime set, which is then passed to
  `uv run pip-audit -r runtime.txt --require-hashes --disable-pip`. This audits the lock file's
  runtime closure, not the CI environment, so tools like `virtualenv` cannot fail it. Fails on any
  finding.
- **Frontend runtime:** `npm audit --omit=dev` at the default level, failing on any finding.
- **Everything, report only:** `uv run pip-audit` and `npm audit` over the full trees, in a job
  with `continue-on-error`.

GitHub mails the failure of a scheduled run to the user who last changed its `cron` line, which is
the owner, who pushes. A public repository disables scheduled workflows after 60 days without
activity. This repository pushes weekly, but the README names the cause in case the mails stop.

An advisory that does not apply to this deployment (react-router's SSR findings are examples) is
handled by upgrading anyway when a fix exists; that is usually cheaper than arguing the case. When
no fix exists yet, a backend advisory may be ignored with `--ignore-vuln <ID>` in the workflow,
with a comment giving the reason and the date to recheck. `npm audit` has no ignore list, so a
frontend advisory without a fix keeps the run red until one is published or an `overrides` entry
pins a patched transitive version.

*Alternatives:* Dependabot (PRs); failing on push (blocks unrelated deploys over a transitive
advisory, and a week with no pushes then reports nothing); a calendar reminder to run the audit by
hand (the same failure mode as the reboot).

### D8. The update routine is a written procedure in `deploy/README`

The routine has two triggers.

**On a red audit:**
1. `uv lock --upgrade-package <name>` for each package reported in the backend; `npm audit fix`
   without `--force` in the frontend. Then `npm install <pkg>@<major>` for anything that needs a
   major version.
2. Each major bump is a commit of its own.
3. Run the full backend and frontend checks.
4. Deploy normally.

**Once a quarter** (a calendar entry for the first week of January, April, July and October, the
same kind of rule as add-deployment 5.3): `uv lock --upgrade` and `npm update`. Minor and patch
updates go in one commit and each major in its own. The 2026-12 state shows why this is needed:
`anthropic` 0.117 → 2.22 and `sqlalchemy` 2.0 → 2.1 accumulated because nothing ever moved them.

### D9. A Litestream bump is a three-part change

Change the tag in `docker-compose.yml` and `restore.sh` together. Re-probe every key in
`litestream.yml` with an invalid value, as add-deployment 2.5 did, because 0.5.x ignores unknown
keys. Run a restore drill and record it in `deploy/README`. The README's drill-log header already
names the Litestream version as a material stack change; the spec now makes that binding.

### D10. add-deployment's Decision 5 is corrected in place

"Image versions are bumped at deploy time" is true, but for a reason the sentence does not give
(BuildKit re-resolution, not an explicit bump). "`unattended-upgrades` patches the OS" was true for
installation only. Both sentences are rewritten to point at this change.

## Risks / Trade-offs

- [An organizer opens registrations at 03:30 Prague time] → The reboot is a minute long, and only on
  nights with a required update. The calendar rule from add-deployment 5.3 is the general
  safeguard for opening windows.
- [A runtime upgrade breaks the stack at 02:00 with nobody watching] → Docker's restart brings the
  same images back. A host that fails to boot is visible to the uptime monitor (add-deployment 5.2,
  still open, so that task gains weight). Hetzner's console gives access without SSH.
- [A floating base image brings a breaking change into an unrelated deploy] → Accepted. Lines are
  narrow (`3.14`, `22`, `2`), `deploy.sh` refuses to report success over an unhealthy app, and a
  rollback rebuilds. `uv:latest` is the widest; it is used only to install from a frozen lock file.
- [The weekly audit stays red over an advisory with no fix, and the owner learns to ignore it] →
  The ignore rule with a reason and a recheck date (D7). An unread red is the state this change
  exists to end, so the routine includes clearing it.
- [The build-cache ceiling is too low and every deploy rebuilds dependencies] → Measure the cache
  after two consecutive deploys and raise the ceiling if the second one rebuilt `npm ci`.

## Migration Plan

1. Repository changes: `cloud-init.yaml`, `deploy.sh`, `check-disk.sh`, `.env.example`, `README`,
   the workflow, and the add-deployment text. These go in ordinary commits.
2. On the host, with the owner's go-ahead: write the two apt/systemd files, run
   `unattended-upgrade --dry-run --debug` and read it, then prune the build cache once, install the
   `check-disk.sh` cron line, and add `DISK_HEARTBEAT_URL`.
3. One manual reboot, on the owner's word, outside any registration window. Verify the running
   kernel, the site and Litestream afterwards.
4. Trigger the weekly workflow by `workflow_dispatch` once and read the result. Given today's
   findings, it is expected to be red, which is the first trigger for the routine in D8.

Rollback: delete the two host files and run `systemctl daemon-reload`, which restores the stock
behaviour. The remaining pieces are additive.

## Open Questions

- None for the owner. Two values are measured during the rollout rather than decided now: the
  cache ceiling (D5) and whether `archive=` matches Docker's origin (D3).
