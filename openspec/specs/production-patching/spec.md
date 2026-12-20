# production-patching Specification

## Purpose
Keep the production host and what runs on it patched: host and container-runtime security fixes that take effect (reboot included), base images and dependencies that follow their release lines, a build cache that cannot starve the database of disk, and a weekly audit that reports vulnerable dependencies.

## Requirements
### Requirement: Host security fixes take effect, not only install
The production host SHALL install operating-system security updates automatically every day, and
SHALL reboot automatically when an installed update requires a reboot to take effect, at a fixed
time at night. An update that is installed but not running does not protect anything: a kernel or
C library fix stays inert until the processes using the old version are replaced, so the reboot
is part of patching, not a separate chore. The host SHALL NOT reboot when no installed update
requires it.

#### Scenario: A kernel update is published
- **WHEN** a kernel security update is published for the host's release
- **THEN** it is installed by a nightly run within about a day of the host's package lists learning of it, and the host is running it after that night's reboot, without anyone acting

#### Scenario: A night with nothing that needs a reboot
- **WHEN** the nightly run installs only updates that take effect without a reboot, or installs nothing
- **THEN** the host does not reboot and the site is not interrupted

#### Scenario: The site after a reboot
- **WHEN** the host reboots for an update
- **THEN** the application, the reverse proxy and the replication process come back by themselves, and mail queued before the reboot is still delivered

### Requirement: The container runtime is patched with the host
The container runtime and its plugins SHALL receive security updates by the same automatic
mechanism and in the same night window as the operating system, even though they are installed
from their vendor's repository and not from the distribution's.

#### Scenario: A Docker security release
- **WHEN** Docker publishes a fixed `docker-ce` or `containerd.io` for the host's release
- **THEN** a nightly run installs it within about a day, and the containers are back up within seconds of the runtime restarting

### Requirement: Base images follow their release line at every build
The images the deployment is built from SHALL be referenced by release line (for example
`python:3.14-slim`), not by a fixed digest, and every build SHALL resolve each line to its current
image, so each deploy carries the newest patch release of each line. The exception is the
replication binary, which is pinned exactly (see "A replication version change is rehearsed").

#### Scenario: A patched Python image is published
- **WHEN** a new `python:3.14-slim` is published and the next deploy runs
- **THEN** the deployed application image is built on it, without any edit to the repository

### Requirement: The host's patch policy is reproducible from the repository
The patching configuration of the host — automatic updates, the extra repository they cover, the
reboot policy and the night window — SHALL be defined in the repository's host bootstrap, so a
host rebuilt from it carries the same policy without anyone recreating it by hand.

#### Scenario: The host is rebuilt
- **WHEN** a new host is created from the repository's bootstrap file
- **THEN** it reboots for required updates and upgrades the container runtime in the same night window as the host it replaces

### Requirement: Builds cannot starve the database of disk
Deploy-time build artifacts that accumulate on the host SHALL be bounded, and the host SHALL raise
an alert before its disk is full. The database writes to the same disk the builds use, so an
unbounded build cache eventually turns into failed registrations and a stalled replica.

#### Scenario: Many deploys over months
- **WHEN** the application is deployed many times
- **THEN** the space the build cache occupies stays under a fixed ceiling rather than growing with each deploy

#### Scenario: Disk running low for another reason
- **WHEN** disk use on the host crosses the alert threshold, whatever the cause
- **THEN** the owner is alerted while the database can still write

#### Scenario: The disk check stops running
- **WHEN** the daily disk check itself stops running
- **THEN** its missing report alerts the owner, the same as a failed check

### Requirement: Vulnerable dependencies are reported weekly
The repository SHALL audit its dependencies against published vulnerability advisories on a
weekly schedule, independent of whether anything was pushed. A finding in a dependency that ships
to production SHALL fail the run, which notifies the owner. A finding only in development and
build tooling SHALL be reported in the run without failing it. The audit SHALL NOT gate pushes or
deploys: an advisory published against a transitive dependency is a reason to look, not a reason a
fix cannot ship.

#### Scenario: An advisory against a runtime dependency
- **WHEN** an advisory is published against a version pinned in the backend's runtime dependencies or in the frontend's production dependencies
- **THEN** the next weekly run fails and the owner receives the failure notice

#### Scenario: An advisory against a test-only tool
- **WHEN** the only finding is in a development or build tool
- **THEN** the weekly run reports it and passes

#### Scenario: A quiet week with no pushes
- **WHEN** nothing is pushed for a week
- **THEN** the audit still runs on schedule

### Requirement: Dependency updates are targeted, and a full refresh is periodic
When the weekly audit reports a finding, the reported packages SHALL be upgraded specifically,
leaving others where they are, and each upgrade that crosses a major version SHALL be its own
commit, so a regression can be traced to one bump and reverted alone. Independently, every
dependency SHALL be refreshed to its current version once a quarter, so that a later security fix
never lands on top of a long accumulated drift. Every upgrade SHALL pass the same checks a code
change does before it is deployed.

#### Scenario: The audit reports a minor-version fix
- **WHEN** the audit reports a finding fixed in a later minor release of one package
- **THEN** that package alone is upgraded, the checks pass, and it ships in an ordinary deploy

#### Scenario: A fix requires a major version
- **WHEN** a finding is fixed only in a new major release
- **THEN** that upgrade is a commit of its own, with whatever code changes the major release requires

### Requirement: A replication version change is rehearsed
The replication binary SHALL be pinned to an exact version, used alike by the running replicator
and by the restore procedure, and SHALL change only together with a check that its configuration
is still read as intended and a restore drill performed on the new version. A replica that a new
version writes in a different format, or a configuration key the new version silently ignores, is
discovered by a rehearsed restore, not by a real one.

#### Scenario: Litestream is upgraded
- **WHEN** the pinned Litestream version is changed
- **THEN** the restore script uses the same version, the configuration is re-verified against it, and a restore drill on it is recorded before the change is considered done

