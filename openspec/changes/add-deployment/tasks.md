## 1. Code hardening (five commits, each independently landable)

- [x] 1.1 `backend/app/db.py`: add `apply_sqlite_pragmas(engine)` registering an
      `@event.listens_for(engine, "connect")` listener that issues `PRAGMA journal_mode=WAL`,
      `PRAGMA busy_timeout=5000`, `PRAGMA synchronous=NORMAL`, `PRAGMA foreign_keys=ON`, guarded by
      `settings.database_url.startswith("sqlite")`; call it on the module-level engine. A function
      rather than an inline listener because the test suite builds its own engine and must run under
      the same pragmas — see 1.2. Implemented with `journal_mode` moved out of the per-connect
      listener: it is a property of the file, and SQLite refuses the switch with "database is
      locked" immediately — without consulting `busy_timeout` — while another writer holds a lock,
      which would turn a moment of contention into connections that fail before serving anything.
      It is therefore set once at engine setup; the listener carries only the session pragmas
- [x] 1.2 `backend/tests/conftest.py`: call `apply_sqlite_pragmas` on the `engine` fixture, so the
      whole suite runs with foreign keys enforced and integrity violations surface in CI rather than
      in production. Then add a test: two sessions, one holding an open write transaction, the other
      performing a write — asserts the second waits rather than raising `OperationalError: database
      is locked`; and a FK test asserting an insert referencing a missing parent is rejected.
      Verified ahead of implementation: the 612-test suite already passes with `foreign_keys=ON`, so
      this is a guard against regression, not a cleanup job
- [x] 1.3 `backend/app/config.py`: add `debug: bool = False`; `backend/app/main.py` lifespan:
      raise `RuntimeError` when `settings.secret_key` equals the dev default and `not settings.debug`;
      `dev.sh` exports `HEMA_SQUIRE_DEBUG=1`. `conftest.py` sets `HEMA_SQUIRE_DEBUG=true` beside the
      existing scheduler/HR lines — every API test boots the app through `TestClient`, so without it
      the guard fails the entire suite. Test both branches
- [x] 1.4 `backend/pyproject.toml`: add `slowapi`; `backend/app/main.py`: wire `Limiter` with
      remote-address key; `backend/app/routers/auth.py`: `5/minute` on login, `3/minute` on signup.
      The address must be the real client: every request arrives from Caddy's container address, so
      an unforwarded key throttles the whole internet as one bucket. The Caddyfile overwrites
      `X-Forwarded-For` with the connecting peer and the Dockerfile runs uvicorn with
      `--proxy-headers --forwarded-allow-ips='*'` (safe: the container publishes no ports). Test:
      a sixth login attempt from one forwarded address receives 429, and a request from a different
      forwarded address in the same window still succeeds. Implemented with the limiter in
      `app/ratelimit.py` (both `main` and the auth router import it, which a limiter defined in
      `main` could not be) and a `rate_limit_enabled` setting the suite turns off — the existing
      tests sign up far more than three accounts a minute from one address
- [x] 1.5 New `backend/tests/test_tenant_isolation.py`: create two tournaments with distinct owners;
      parameterize over every console-scoped route (47 discovered) and assert tournament B's
      organizer is refused on tournament A's resources. This test is the standing guard on the
      multitenant boundary — new console endpoints join it by existing. Two deviations from the
      task as written, both forced by what the code actually does:
      (a) discovery cannot walk `app.routes`: this FastAPI version includes routers lazily, so
      `app.routes` holds `_IncludedRouter` wrappers and yields zero endpoints. Discovery recurses
      into the included routers instead, and identifies console scope by finding
      `require_console_access`/`require_tournament_owner` in the handler source.
      (b) refusal is asserted as 403 exactly, not 403-or-404. Verified by neutralizing the checks
      across the app: all 47 routes then answer 404 (the handler runs and fails to find a
      sub-resource) except `DELETE /api/tournaments/{slug}`, which answers 204 and deletes another
      organizer's tournament. Accepting 404 would have left the test green through the removal of
      46 of 47 checks; requiring 403 makes it fail on all 47. Endpoints whose body validation would
      answer 422 before the check runs carry a request body in the test's `BODIES`/`FILES` tables,
      and a new one without an entry fails loudly rather than passing vacuously
- [x] 1.6 `backend/app/mail.py`: add `SmtpMailer` (stdlib `smtplib`, STARTTLS); `get_mailer()`
      returns it when `settings.smtp_host` is set, `OutboxMailer` otherwise; `config.py` gains
      `smtp_host`, `smtp_port=587`, `smtp_user`, `smtp_password`. Test selection logic; send path
      by stubbed SMTP

## 2. Deployment artifacts (in `deploy/`, drafted with this change — review, don't rewrite)

- [x] 2.1 Review `Dockerfile`: three stages (node build of `frontend/`, python backend via `uv sync
      --frozen`, caddy with `dist/` at `/srv`); backend entrypoint runs `alembic upgrade head`
      then `uvicorn --workers 1 --proxy-headers`. The base image tracks
      `backend/pyproject.toml`'s `requires-python` — bump both together or `--frozen` fails.
      Both targets built locally (podman): `uv sync --frozen` installs 63 packages on 3.14, the
      frontend stage emits `dist/`. Base images are fully qualified (`docker.io/library/...`)
      because podman resolves bare names only through short-name aliases, which `caddy` lacks
- [x] 2.2 Review the root `.dockerignore`. Docker does not honour `.gitignore`, and the build
      context is the repository root: without it `COPY backend/ ./` lands the host `.venv` on top of
      the image's own and bakes local databases into the image. Verified in the built image:
      `/app` holds only the venv, `alembic/`, `app/`, `tests/` and the manifests, and
      `/app/.venv/bin/python` resolves to the image's own `/usr/local/bin/python3.14` — a
      host-copied venv would point into `/home/` and fail to import
- [x] 2.3 Review `docker-compose.yml`: `app` (internal :8000, `/data` volume, `/secrets` read-only,
      healthcheck on `/api/health`), `web` (Caddy, 80/443, cert volume), `litestream` (shares
      `/data`, config mounted read-only); all `restart: unless-stopped`. Only `app` takes the full
      `env_file`; Caddy and Litestream receive the two and five variables they need, so the signing
      key and SMTP password stay in one container. Litestream is pinned to `0.5.16` and
      `restore.sh` uses the same tag: 0.5 replaced the remote format, so a 0.3 binary cannot read a
      0.5 replica.
      The task's premise — that the first run of this file would be the server — turned out to be
      wrong, so the file was exercised locally instead of read: `podman-compose` 1.0.6 brought all
      three services up against a MinIO container standing in for the replica bucket. Confirmed
      running: alembic migrated the fresh volume and uvicorn served; `podman inspect` shows the app
      with no published ports, `/secrets` mounted read-only, `unless-stopped` on all three; Caddy
      served the SPA (including the deep-path fallback) and proxied `/api/health` and
      `/api/tournaments`; litestream replicated the real 1.4 MB migrated database. The compose file
      itself was also validated by the genuine Compose v2 binary (`docker compose config`, v5.5.0):
      no warnings, `.env` interpolated from the project directory as the header claims, `./secrets`
      resolved relative to `deploy/`, healthcheck preserved as a `CMD` array.
      Two deviations, both local-only and neither a defect in the file: the published ports had to
      be remapped off 80/443 (rootless podman, `ip_unprivileged_port_start = 1024`), and
      podman-compose flattens the healthcheck's `CMD` array through `sh`, which mangles its
      quoting and reports the container as never becoming healthy — the same command run directly
      in the container exits 0, and Compose v2 keeps the array form
- [x] 2.4 Review `Caddyfile`: site address from `$SITE_ADDRESS`, `/api/*` proxied, SPA fallback,
      `X-Forwarded-For` overwritten rather than appended (a client must not choose the address the
      throttle counts against). `caddy validate` reports the config valid with one warning calling
      that `header_up` unnecessary; the warning assumes passthrough is the intent and is expected
      here — removing the line to silence it reintroduces the appended, client-influenced header,
      and with a single value the address is correct whichever end of the list uvicorn reads
- [x] 2.5 Review `litestream.yml`: written for Litestream 0.5.x — single `replica`, retention in the
      global `snapshot` block (672h; days are not a valid unit), periodic validation, credentials and
      region from environment. The 0.3-era shape (`replicas:` list with a per-replica `retention:`)
      is silently not read by 0.5, so config and image version move together.
      Verified against the pinned 0.5.16 image rather than against the documentation, because that
      image ignores unknown config keys outright — a clean parse proves nothing about whether a key
      is read. Each field was probed by giving it an invalid duration: `snapshot.interval`,
      `snapshot.retention` and `validation.interval` all fail with `cannot unmarshal into
      time.Duration`, so all three are genuinely parsed, and `28d` fails the same way, confirming
      the comment about days. The 6 h validation monitor also appears in the daemon's startup log.
      Then the whole loop was rehearsed end to end against a local MinIO: replicate with this exact
      file, restore with `restore.sh`'s exact URL and flags, `-integrity-check full` passed, and the
      restored copy held the row written after the snapshot. Repeated afterwards against the real
      migrated schema from the compose stack — 26 tables, alembic head `b3d1f0a72c45`,
      `PRAGMA integrity_check` ok and `PRAGMA foreign_key_check` empty (task 4.2 rehearsed early).
      One finding that changes tasks 4.3 and 5.2, recorded there: `litestream snapshots` does not
      exist in 0.5.x
- [x] 2.6 Review `cloud-init.yaml` and fill the SSH public key placeholder. Note the top-level
      `groups: [docker]`: cloud-init creates no groups implicitly and Docker is installed later, so
      removing it makes `useradd` fail — no SSH on a key-only host.
      Reviewed; `cloud-init schema --config-file` (cloud-init 26.1 on Ubuntu 24.04) reports the file
      valid. The review changed two things. The hardening drop-in was renamed from
      `99-hardening.conf` to `00-hardening.conf`: sshd keeps the FIRST value it reads for a keyword
      and reads `sshd_config.d/*.conf` in lexical order, so a `50-cloud-init.conf` — which
      cloud-init writes whenever `ssh_pwauth` is set, by this file or by the provider's vendor-data
      — silently wins over a 99- file. Verified on 24.04 with a competing 50- drop-in: `sshd -T`
      reports `passwordauthentication yes` at 99- and `no` at 00-, so the file as originally written
      could have left password login enabled on a host whose whole point is key-only access.
      `ssh_pwauth: false` was added alongside it so cloud-init's own drop-in agrees rather than
      competes, and `curl` was added to `packages:` since `runcmd` pipes get.docker.com through it.
      The placeholder is filled with a fresh ed25519 key generated for this purpose
      (`~/.ssh/hemasquire_deploy`), since the workstation had no key at all. Its private half exists
      on that one machine and nowhere else, so it joins `deploy/.env` in the password manager —
      by the same argument as Decision 7: material that survives only on the host you might be
      replacing is not backed up. Without it the way in is the Hetzner web console
- [x] 2.7 Copy `.env.example` → `.env` on the server (`chmod 600`) and fill: `HEMA_SQUIRE_SECRET_KEY`
      (`openssl rand -hex 32`), `HEMA_SQUIRE_OWNER_EMAIL`, SMTP credentials, R2/B2 endpoint,
      bucket, region and scoped keys, `SITE_ADDRESS=hemasquire.eu`. Store the filled file in the
      password manager at the same time — a new host cannot boot without it.
      The file exists as of 2026-08-25: `chmod 600`, owned by `squire`, with the signing key
      generated *on the server*, so it has never touched the build machine. Three groups are
      deliberately empty, and each disables a feature rather than breaking one — SMTP (so
      `get_mailer()` returns `OutboxMailer`: mail is recorded and not sent), the Anthropic key
      (the LLM table-import path), and `HEMA_SQUIRE_GOOGLE_CREDENTIALS_PATH` over an empty
      `deploy/secrets/` (the Sheets export). The five REPLICA_/LITESTREAM_ variables are empty
      because 3.1 is deferred.
      **Left open deliberately: the password-manager copy, which is the half of this task that
      makes it a backup.** Until it exists the signing key lives on exactly one disk, and losing
      the host invalidates every token ever issued — the part of a restore the replica does not
      carry. Task 5.1's drill is blocked on it too, since the drill is only a drill if it uses
      material that survives the host
      **Reopened for mail (2026-10-25):** the SMTP group can no longer stay empty past the next
      deploy (Decision 6, task 4.4). Fill `HEMA_SQUIRE_SMTP_HOST`, `_SMTP_PORT=587`, `_SMTP_USER`,
      `_SMTP_PASSWORD` from 3.5, keep `HEMA_SQUIRE_EMAIL_SENDER=noreply@hemasquire.eu`, and add
      `HEMA_SQUIRE_PUBLIC_BASE_URL=https://hemasquire.eu` — the app refuses to start with SMTP set
      and the origin at its localhost default. The SMTP password joins the password-manager copy.
      `HEMA_SQUIRE_PUBLIC_BASE_URL=https://hemasquire.eu` appended on the server 2026-10-28; it
      takes effect when the next `up -d` recreates the container. The SMTP group was filled the
      same day (Brevo, `smtp-relay.brevo.com:587`); the key was typed on the server through a
      hidden `read`, so like the signing key it has never crossed the build machine. Until that
      deploy the running `c54a7ba` container keeps its old environment — recreating it on that
      commit would send real mail with links built before the public origin existed
      **Closed 2026-10-29.** The SMTP group now holds Scaleway TEM's credentials (3.5), and the
      filled `.env` is in the password manager — the half that made this task a backup. The
      `.env.bak-brevo` taken before the switch is deleted from the server, so no Brevo key
      survives there, and the Brevo account is closed
- [x] 2.8 `deploy/.env.example`: add `HEMA_SQUIRE_PUBLIC_BASE_URL=https://hemasquire.eu` to the
      email group, with a comment that every mail link is built from it and that the app refuses
      to start with SMTP set and the origin unset

## 3. Provider setup (console clicking, ~30 minutes)

- [x] 3.1 **Deferred 2026-08-24 for the ~1 month testing period; due before real use.**
      Create the object-storage bucket (Backblaze B2, or Cloudflare R2), private, with an API
      key scoped to that bucket only. Note the region value the provider expects (`auto` for R2,
      a real region such as `eu-central-003` for B2) — it goes in `REPLICA_REGION` and into the
      restore URL. Not Hetzner's own object storage: a replica sharing the server's account
      dies with it. Turning it on later is `docker compose up -d litestream` once the five
      REPLICA_/LITESTREAM_ variables are filled; it snapshots the database as it then stands,
      so nothing needs migrating — but everything written before that moment was never backed up.
      `deploy/verify-replica.sh` checks the bucket before Litestream is pointed at it.
      **Provider chosen 2026-11-01: Backblaze B2, `eu-central-003`.** Both candidates are free at
      this size (about 3 MB, under 100 MB with 28 days of snapshots); B2 has a real EU region and
      an official Litestream guide. The bucket must be set to "Keep only the last version": B2
      keeps every version by default, so files Litestream retires at 28 days could otherwise stay
      stored as hidden versions, which breaks the retention argument in `litestream.yml`. Confirm
      on the live bucket that retired files really disappear.
      Done 2026-11-01: `verify-replica.sh` passed on the server (write and read back, anonymous GET
      401, key sees no other bucket) and `litestream` was started with `--no-deps`, so the changed
      `.env` did not recreate `app`. Still to confirm: a day on, that retired files left no hidden
      versions, since B2 holds a hidden version for a day before deleting it.
      **2026-12-17:** retention never ran. B2's transaction cap has refused Litestream's listings
      since 2026-11-01, see change fit-replica-in-b2-free-tier, whose task 3.5 makes this check
- [x] 3.2 Create the CX23 (Falkenstein/Nuremberg) with `cloud-init.yaml` as user data.
      Done, with two deviations on the record. The location is `hel1-dc2` — Helsinki, not
      Falkenstein or Nuremberg; still Hetzner, still the EU, so nothing in Decision 1 or the
      data-residency posture changes, but the task text said Germany and the machine is in Finland.
      And the first attempt was created *without* the user data: `cloud-init status` cheerfully
      reported `done` over an empty `/var/lib/cloud/instance/user-data.txt`, leaving a bare host
      with no `squire`, no Docker and `passwordauthentication yes`. Hetzner accepts user data only
      at creation and offers no way to attach it afterwards, so the fix was to destroy and recreate
      — the reason to check `/var/lib/cloud/instance/user-data.txt` on any new host before trusting
      that the file ran.
      The recreate then used the pre-review copy of `cloud-init.yaml` (the working tree was on
      `main`, which did not yet carry the fix) with the SSH key pasted in by hand, so the host came
      up with `99-hardening.conf`. Corrected in place afterwards by renaming the drop-in to
      `00-hardening.conf` and reloading sshd — verified before and after with `sshd -T`, and by
      opening a fresh connection rather than trusting the session already held.
      Final state, verified over SSH: instance `<INSTANCE_ID>`, 2 vCPU / 3.7 GiB / 38 GB (the CX23
      shape), Ubuntu 26.04 LTS, `cloud-init status: done` with zero errors in its log; Docker 29.7.2
      active with `squire` able to reach the socket, the Compose v2 plugin at v5.5.0 — the same
      version that validated `docker-compose.yml` in task 2.3; `unattended-upgrades` active; git
      2.53.0; `/opt/hema-squire` present, owned by `squire` and empty, so 4.1's clone will not be
      refused; `:22` the only listening socket. Access is `ssh hemasquire` — an `~/.ssh/config`
      alias for `squire@<SERVER_IP>` using `~/.ssh/hemasquire_deploy`; root login is refused
- [x] 3.3 Attach a Hetzner Cloud Firewall: inbound 22/80/443, nothing else.
      Verified from outside the host rather than by reading the console back, because the console
      shows what was saved and not what is enforced. The evidence is the difference between a
      refusal and a silence: 22 accepts; 80 and 443 answer RST, meaning the packet reached the host
      and found nothing listening yet, so the rule admits them; 8080 and 3306 time out, dropped
      before the host. Prior to attaching, 3306 answered RST like the rest, which is what makes the
      timeout proof that the rule set is live.
      One deliberate departure from "nothing else": the ICMP rule is kept. Path MTU Discovery is
      carried by ICMP type 3 code 4, and dropping it produces exactly the failure that is hardest to
      attribute — a connection that establishes and then stalls on the first large response, only
      for clients behind a lower-MTU path. On IPv6 it is worse than a degradation, since neighbour
      discovery rides on ICMPv6. The security it would buy is nil against Decision 5's threat model:
      untargeted scanners find hosts over TCP, and 22/80/443 already answer. Keep the rule; it is
      not an oversight
- [x] 3.4 Point the `hemasquire.eu` **A** record at the server. No AAAA: Docker on
      this host has IPv6 disabled (no `daemon.json`, bridge `EnableIPv6: false`,
      empty ip6tables DOCKER chains), so a published container binds IPv4 only.
      A AAAA would break HTTP-01 issuance, since Let's Encrypt prefers IPv6.
      See deployment_state.md.
      Done and verified 2026-08-24: apex and `www` both resolve to the server,
      TTL 300, no AAAA at either name, and 1.1.1.1 / 8.8.8.8 / 9.9.9.9 /
      208.67.222.222 agree, so it has propagated. No CAA record exists, so
      nothing blocks Let's Encrypt. Port 80 answers `connection refused` from
      outside — the firewall passes it and nothing is listening yet, which is
      the expected pre-deploy state.
      **Correction after the first deploy (2026-08-25): the stated reason is
      wrong, the decision is not.** A published container does *not* bind IPv4
      only — `docker-proxy` listens on `[::]:80` and `[::]:443` whatever the
      bridge and ip6tables do, and the host answered 308 on 80 and 200 on 443
      over its own global v6 address. Keep the record A-only anyway, for the
      reason the original argument never reached: whether the Hetzner firewall
      passes IPv6 at all is still untested, and its rules carry explicit source
      CIDRs. See deployment_state.md, "Docker does answer on IPv6".

- [x] 3.5 Mail provider and sender domain. **Due before the next deploy (4.4).**
      Pick an EU transactional SMTP provider that offers STARTTLS on 587 (Brevo, Mailjet,
      Scaleway TEM, or SES in an EU region); create SMTP credentials scoped to sending only.
      Verify `hemasquire.eu` with it and publish in DNS: the provider's SPF include (one SPF
      record for the domain — merge rather than add a second), its DKIM record(s), and
      `_dmarc.hemasquire.eu` as `v=DMARC1; p=none; rua=mailto:<owner address>` to start.
      Confirm each record from outside with `dig TXT` against two public resolvers before
      trusting the provider's green tick. Tighten DMARC to `quarantine` once a few weeks of
      reports show only the provider sending.
      **In progress 2026-10-28 — Brevo.** The domain's DNS is at Czechia.com (`ns1.regzone.*`);
      their editor wants a trailing dot on every CNAME target. Published and confirmed on all three
      authoritative servers and on 8.8.8.8 at serial `2026102802`: the `brevo-code` TXT at the apex,
      CNAMEs `brevo1._domainkey`/`brevo2._domainkey` → `b1`/`b2.hemasquire-eu.dkim.brevo.com.` (the
      chain ends in an RSA key), and `_dmarc` as `v=DMARC1; p=none; rua=mailto:rua@dmarc.brevo.com`.
      Two departures from the text above. Brevo asks for no SPF record: it sends with its own
      Return-Path, so SPF never aligns and DMARC passes on DKIM alone. And `rua=` points at Brevo
      rather than the owner's address: a report address outside `hemasquire.eu` is honoured only if
      its domain publishes an authorization record for this one, which Gmail does not, and the
      domain itself has no MX. Brevo's address carries that authorization. Revisit when tightening
      to `quarantine` — that step needs reports someone reads (a DMARC digest service gives an
      address that works). The three branding CNAMEs (`mail`, `r.mail`, `img.mail`) were left out:
      they exist for tracked links, and click tracking is to be off for mail that carries a
      verification link
      **Brevo abandoned 2026-10-29 for Scaleway TEM.** The first real send passed DKIM and DMARC
      and landed in Proton's inbox, but Brevo rewrote the plain-text body as HTML with two 1×1
      open-tracking images and added a one-click `List-Unsubscribe`; mail-tester scored 7.6, every
      deduction Brevo's. Open tracking cannot be turned off below Brevo's Enterprise tier, and an
      unsubscribe click would suppress a fencer's registration and payment mail at the provider,
      outside anything Squire can see. TEM states that mail is never used for tracking and offers
      no open or click events at all. Nothing in the app changes: `smtp.tem.scaleway.com:587`
      with STARTTLS is what `SmtpMailer` already speaks. Cutover keeps mail flowing throughout:
      TEM's records are published beside Brevo's — SPF `v=spf1 include:_spf.tem.scaleway.com -all`
      (the domain's only SPF record), TEM's DKIM TXT, and Scaleway's blackhole MX at priority 10
      (accepted knowing that a reply to `noreply@` is then lost rather than bounced) — and
      confirmed with `dig`; then the four SMTP variables are swapped on the server and `app` alone
      is recreated; 4.3's mail checks are rerun; only then are the Brevo records and account
      removed. `rua=` is dropped from `_dmarc` with them, since it names Brevo's collector; it
      returns with a report-reading service when the policy is tightened to `quarantine`.
      Cut over 2026-10-29. TEM's SPF, DKIM (selector = the Project ID, a 2048-bit RSA key that
      decodes whole, so the registrar's editor did not truncate it) and blackhole MX confirmed on
      all three authoritative servers and on 1.1.1.1/8.8.8.8, and `_dmarc` is `v=DMARC1; p=none;`
      at serial `2026102904`. The Brevo records had been removed before the server was switched,
      so for a while Brevo would have sent unsigned; nothing was sent in that window. The first
      sends after the switch failed `535 5.7.8 Permission denied` — the SMTP username is the
      Project ID and the password the IAM key's secret, and a key without a Transactional Email
      policy on that project answers the same way as a wrong one. The durable outbox held both
      messages for retry rather than dropping them, and sent both on their fifth attempt at
      20:11 once login succeeded (`sent_at` set, `raw` null). mail-tester then scored **10/10**
      **Closed 2026-10-29** (ticked 2026-12-17; the box had been left open). One part of the text
      above is not done and does not hold this task open: tightening DMARC to `quarantine`. It
      needs reports someone reads, and `_dmarc` carries no `rua=` since Brevo left, so it waits
      for a report-reading service

## 4. First deploy

- [x] 4.1 Clone the repo to `/opt/hema-squire`, place `.env`, `mkdir -p deploy/secrets` (with the
      Google service-account JSON if the Sheets export is wanted; an empty directory disables it),
      run `docker compose -f deploy/docker-compose.yml up -d --build app web` — naming the two
      services while 3.1 is deferred. Starting all three with the REPLICA_ variables empty leaves
      Litestream restarting forever under `unless-stopped`, which trains you to ignore a failing
      container. Nothing depends on `litestream`, so the site is unaffected by its absence.
      Done 2026-08-25 at `bca17d6`, cloned over HTTPS (the repo is public, so the host needs no
      deploy key). Both images built on the host; `docker compose config` reported no warnings
      against the real `.env` before anything was started. `app` migrated the fresh volume through
      the whole chain to head `b3d1f0a72c45` and was healthy within 5 s of start; `web` obtained
      certificates for both names on first boot. Confirmed on the running stack: `app` publishes
      no ports, `/secrets` is mounted read-only, both carry `unless-stopped`, and `docker` is
      enabled at boot, so a reboot brings the site back unattended.
      One surprise worth carrying forward: `docker-proxy` listens on `[::]:80` and `[::]:443`, not
      IPv4 only — see the IPv6 note under 3.4 in deployment_state.md
- [x] 4.2 Run `PRAGMA foreign_key_check` against the production DB once (empty result expected on
      a fresh DB; on any migrated data, resolve findings before proceeding).
      Empty, as expected on a fresh database; `integrity_check` returns `ok`, the file is in `wal`
      mode (task 1.1 confirmed in production rather than in a test), the head is `b3d1f0a72c45`,
      and the schema holds 24 tables — the 23 declared by the models plus `alembic_version`. Note
      that the count corrects the "26 tables" recorded from the local rehearsal, which counted
      something else; 24 is the whole schema at this head.
      The database is `/data/hema_squire.sqlite`, from `settings.database_url` — **not**
      `/data/squire.db`. Guessing that name once created a stray 0-byte file there, since
      `sqlite3.connect` makes what it cannot find; it was removed. Open the production file with
      `mode=rw`/`mode=ro` URIs so a wrong path fails loudly instead of silently succeeding
- [x] 4.3 Verify: HTTPS answers on the domain, `/api/tournaments` responds, a signup round-trips,
      a reminder email arrives via SMTP, and the replica is live — `litestream snapshots` is a 0.3
      command that 0.5.x does not have; use `litestream ltx s3://$REPLICA_BUCKET/hema-squire?...`
      (or `litestream status`) and expect the daemon's log to show `replica sync` lines advancing.
      Confirm the throttle keys on the client by exceeding the login limit from one address and
      succeeding from another. First boot also populates the fighters index in the background
      (`hr_auto_refresh`), which takes a while and is not a failure.
      **Passed 2026-08-25**, everything the two deferrals allow:
      HTTPS answers 200 on the apex with a valid Let's Encrypt certificate (issued over
      `tls-alpn-01`, not HTTP-01 — worth knowing, because the ordering note's "validates over port
      80" is the fallback, not what actually ran); plain HTTP answers 308 to HTTPS; `www` answers
      301 to the canonical host preserving a deep path and its query. `/api/health` returns
      `{"status":"ok"}`, `/api/tournaments` returns `[]`, and an unknown deep path returns the
      SPA's `index.html` rather than a 404.
      Signup round-tripped: 201 with a token, that token read `/api/account`, and login with the
      same credentials returned another. The probe account was deleted afterwards so the owner
      address stays unclaimed and the fencers table is empty for real use.
      The throttle was confirmed in both directions, which matters more than the 429 alone. The
      sixth login from one address returned 429 while a login from a *different* address succeeded
      in the same window — so the bucket is per-client and not one global bucket keyed on Caddy's
      container address. The app's logs record the real public address of the caller, and a request
      carrying a forged `X-Forwarded-For` was still counted against the caller's own bucket, which
      is task 2.4's overwrite doing its job. (Note that malformed bodies answer 422 *before* the
      limiter runs, the same ordering task 1.5 documents, so a probe with an invalid address never
      reaches the throttle and looks like a broken limit.)
      The fighters index populated on first boot: 20,339 fighters, `hr_index_refreshes` status
      `ok`, about a minute after start — which also proves outbound HTTPS from the container.
      **Outstanding, both blocked on deliberate deferrals rather than on defects:** the SMTP
      reminder email (no credentials filled; `OutboxMailer` is in use, so nothing leaves the host),
      and the replica being live (3.1). Both need this task reopened when their deferral ends
      **Mail criteria, revised 2026-10-25** (signup now depends on them): an account created on
      the domain with a Gmail and a Seznam address receives its verification mail in the inbox,
      not spam; its link opens `https://hemasquire.eu/verify#…` and signs in; the row in
      `outgoing_mail` has `sent_at` set and `raw` null; a message sent to mail-tester.com scores
      9/10 or better with SPF, DKIM and DMARC passing; and a registration on a test tournament
      delivers its confirmation with the QR attachments and the tournament link
      **Through Scaleway TEM, 2026-10-29:** Gmail received the verification mail in the inbox and
      its link signed in; mail-tester 10/10; every `outgoing_mail` row has `sent_at` set and `raw`
      null, the two that met the `535` included. Seznam skipped at the owner's call — not verified.
      A registration on a test tournament delivered its confirmation with both QR attachments;
      the CZK code pays from a Czech banking app, the EUR code is refused. Two findings, both
      outside this change: the EUR code is a SPAYD string with `CC:EUR`, a Czech format the
      foreign payers it exists for will mostly not read (EPC/SEPA QR needs a beneficiary name the
      tournament does not store); and the confirmation came in Czech to an English-preferring
      account, because the create dialog sends no language and every tournament is `cs`
      **Replica live 2026-11-01, on B2.** The first snapshot of 1.96 MB is in the bucket at levels
      0, 1 and 9, `replica sync` lines show `txid.replica` equal to `txid.db`, and no ERROR or WARN
      appeared in the daemon's first minutes. Seznam stays unverified, by the owner's call

- [x] 4.4 **Do not deploy `main` from `3af13b1` on until 3.5 and the mail half of 2.7 are done.**
      From that commit an account exists only once its address is verified by mail; deployed with
      the SMTP group empty, every signup waits for a message that is written to `/data/outbox`
      and never sent, and the verification link in it points at localhost. The deploy that ends
      this is also the one that runs the `outgoing_mail` migration; verify with 4.3's mail criteria
      immediately after it
      Deployed 2026-10-28 with the SMTP group and the public origin filled; the `outgoing_mail`
      migration ran with it. Verified by 4.3's mail checks, rerun after the switch to TEM. The test
      accounts made for those checks are deleted

## 5. Restore drill and monitoring (definition of done)

- [x] 5.1 On a scratch machine (or locally), run `deploy/restore.sh` against the production
      replica and boot the app on the restored file (the script runs a full integrity check as part
      of the restore); verify a known registration is present. Use the
      password-manager copy of `.env`, not the production host's — the drill proves recovery only if
      it uses material that survives the host. Record the date in `deploy/README` — the drill
      repeats when the stack changes materially.
      Performed 2026-11-01 on the workstation from the B2 replica with the password-manager copy
      of `.env`. `restore.sh` ran under podman's docker shim; `integrity_check` is `ok`. The commit
      running in production, `44cdd02`, booted on a copy of the file with scheduler, sweeps, HR
      refresh and SMTP off: alembic at head `d4f6a8c1e3b5`, `/api/health` ok, `foreign_key_check`
      empty, and 8 tournaments, 5 fencers, 4 registrations, 8 mails, matching production. The known
      registration was checked by count, not by name. All restored copies were then deleted
- [x] 5.2 Register `/api/health` with an uptime monitor; add a Hetzner console CPU alert (sustained
      high load on an idle-by-design machine is the compromise signature); and add a replication
      check — a Litestream that dies or meets a rotated key fails silently, and neither uptime nor
      CPU moves. "Silently" is literal, and worse than the sentence assumed: with an unreachable
      endpoint the 0.5.16 daemon logs `replicating to ...` and then nothing at all — no error, no
      exit, the container stays up. So the restart-count alarm suggested here would never fire and
      is not an acceptable substitute; the check must look at the replica. Use the age of the newest
      LTX file (`litestream ltx` against the replica URL — `snapshots` is a 0.3 command that 0.5
      does not have), daily, alerting when it is older than a day.
      **Corrected 2026-11-01, age alone does not work.** Rehearsed on 0.5.16 with a file replica
      and a 1-minute snapshot interval: a database with no writes produced no new snapshot in over
      three minutes, so a quiet day would look exactly like a stalled replica and the alarm would
      teach the owner to ignore it. The check must instead compare positions: alert when the
      replica cannot be listed, or when its newest `max_txid` stays behind the database's. The
      daemon's `replica sync` log lines carry both (`txid.replica`, `txid.db`). Also observed: with
      an endpoint whose name does not resolve, 0.5.16 does log `sync error` at ERROR, so "logs
      nothing" holds for the case first measured and not for every unreachable endpoint. Nothing
      reads those logs, so the need for this check stands.
      `deploy/check-replica.sh` implements it: `litestream status` gives the database's position,
      `litestream ltx -level all` the replica's half a minute later, so a concurrent write cannot
      read as lag. Success pings healthchecks.io, a detected failure pings `/fail`, and silence
      alarms by itself. Exercised with stubs for ok, behind, empty, unlistable, stopped daemon and
      missing URL. Known limit: the local position advances only when the daemon writes LTX, so a
      daemon alive but no longer reading the WAL would pass. The stated outcome stays open until
      the uptime and CPU alerts exist. The cron is installed on the server (05:17 UTC) and its
      first run on 2026-11-01 answered `ok` with both positions at `...0002` and pinged. The
      `6fece8d` deploy then gave the first real write: migration `e5a7c9b1d3f6` moved the database
      to `...0004` and the replica followed without Litestream being restarted.
      **2026-12-17:** the check has failed every day since 2026-11-02 (B2 transaction cap) and
      nobody received the alarm; see change fit-replica-in-b2-free-tier
      **2026-12-19, CPU alert:** Hetzner's console has none (owner), so the owner chose a host check
      over an off-host poller of the metrics API (design, Detection). `deploy/check-load.sh`, cron
      every 15 minutes, reads the 15-minute load average and pings `/fail` after three readings
      over 1.5 in a row (sysstat 2026-12-11..19: idle ~0.14, highest 0.51 on the deploy day).
      Exercised with stubs: ok, 1/3 and 2/3 high, reset by a normal reading, the alarm at 3/3 and
      past it, recovery, unparsable load, empty URL. Live 2026-12-19: the owner created the check
      (period 15 min, grace 30 min, Telegram) and wrote `LOAD_HEARTBEAT_URL` through a hidden
      prompt; the host pulled b7bc2a8, the crontab carries the `*/15` line, and a run by hand at
      12:37:39 UTC logged `ok: 15-minute load 0.00`. Still open: the uptime monitor
      **Uptime monitor, 2026-12-19:** the owner set up UptimeRobot (HTTP(s) on
      `https://hemasquire.eu/api/health`, 5-minute interval, alert contact tested) and reports it
      up. Not visible from the host: Caddy keeps no access log and the app does not log health
      requests, so the monitor's own dashboard is the record
- [x] 5.3 Add a calendar rule, not a technical control: no deploys during a tournament's opening
      window
      Done 2026-12-19 on the owner's word: `deploy/README` › Deploy windows states it (no deploy,
      manual restart or reboot from two hours before an opening until an hour after at least),
      and `deploy/upcoming-openings.sh` lists the next 14 days' openings read-only from the live
      database; first run on the host answered `0 opening(s) in the next 14 days`
