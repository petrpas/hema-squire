## Why

A read-only check of the production host on 2026-12-17 found that patches arrive but do not take effect, and that nothing watches the application's libraries. The host has not rebooted since 2026-08-23, so it runs kernel `7.0.0-29` with `7.0.0-48` installed and 21 packages, `libc6` among them, waiting for a reboot. Docker comes from Docker's own apt repository, which `unattended-upgrades` skips. The BuildKit cache has grown to 16.8 GB on a 38 GB disk, the same disk the SQLite database writes to. And the lock files pin 44 backend and 17 frontend findings that a non-blocking audit nobody reads has reported on every push.

The same check corrected a belief written into add-deployment's Decision 5: the base images are not stale. BuildKit re-resolves `python:3.14-slim`, `node:22-slim`, `caddy:2-alpine` and `uv:latest` against the registry on every build, so each deploy already picks up the current patch of each line.

## What Changes

- **Host reboots itself when a patch needs it.** `unattended-upgrades` reboots automatically, but only when `/var/run/reboot-required` exists, at a fixed night time. The daily upgrade run moves into the same night window, so an upgrade and the reboot it needs happen together.
- **Docker is upgraded with the OS.** Docker's apt origin joins `unattended-upgrades`, so `docker-ce`, `containerd.io` and the Compose and Buildx plugins are patched in the same window.
- **The host configuration lives in `cloud-init.yaml`**, so a rebuilt host comes up with the same policy and does not depend on someone remembering it.
- **The build cache is capped.** `deploy.sh` prunes the BuildKit cache down to a fixed ceiling after a healthy deploy, and a daily disk check alarms before the disk can fill under the database.
- **Weekly dependency audit.** A scheduled GitHub Actions workflow audits the backend and frontend dependencies that ship to production. A finding fails the run, and GitHub mails the owner. Development-only findings are reported without failing. The existing per-push audit job is unchanged.
- **An update routine.** When the audit fires, the reported packages are upgraded in a targeted way, and each major-version bump goes in its own commit. Once a quarter all dependencies are refreshed together, so versions never drift as far as they have now. A Litestream version bump also means a config re-check and a new restore drill.
- **add-deployment's Decision 5 is corrected** to say what actually refreshes the images and what patches the host.

Not in scope: the library upgrades themselves (the first run of the routine, done after this change lands), Dependabot or Renovate (both open pull requests, which this phase does not use), pinning base images by digest, and Ubuntu Livepatch.

## Capabilities

### New Capabilities
- `production-patching`: how each layer of the production stack receives security fixes and when they take effect: host OS and kernel, the container runtime, base images, application dependencies and the replication binary. It also covers the disk headroom that keeps deploys from starving the database.

### Modified Capabilities
<!-- `deployment` is still in the open add-deployment change, not in openspec/specs/, so it cannot carry a delta here; this change adds its own capability instead. -->

## Impact

**Deploy** (`deploy/`): `cloud-init.yaml` (unattended-upgrades reboot policy, Docker origin, timer override), `deploy.sh` (build-cache prune after a healthy deploy), new `check-disk.sh` (daily, own heartbeat), `.env.example` (`DISK_HEARTBEAT_URL`), `README` (patching routine; drill log note on Litestream bumps).

**CI** (`.github/workflows/`): new scheduled `audit-weekly.yml`; `ci.yml` untouched.

**Production host**: the same apt configuration and timer override applied by hand, since cloud-init runs only at creation; a host crontab line for `check-disk.sh`. This needs one manual reboot to bring the running kernel and libc up to what is installed, and one manual cache prune. Both need the owner's go-ahead at the time.

**Docs**: `openspec/changes/add-deployment/design.md` Decision 5.

**Availability**: about a minute of downtime on a night when a reboot is required, and a few seconds when Docker is upgraded, both inside the night window.
