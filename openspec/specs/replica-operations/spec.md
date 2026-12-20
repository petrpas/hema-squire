# replica-operations Specification

## Purpose
Keep the off-host replica working in practice: inside the storage provider's free request allowance, with retention enforced on the bucket itself, and with an alarm that a person actually reads.

## Requirements
### Requirement: Replication stays inside the provider's free request allowance
The replicator's periodic work SHALL issue few enough bucket listings per day to stay well inside
the storage provider's free daily allowance, with room for a restore on the same day. A provider
cap that refuses listings does not stop uploads at once, but it stops compaction and retention,
and it stops replication altogether the next time the replicator restarts. So exceeding the cap
is a replication failure, not a cost question. How often committed writes are uploaded SHALL NOT
be reduced to achieve this.

#### Scenario: An ordinary day
- **WHEN** the replicator runs for a day with production's write pattern
- **THEN** the provider's report shows listings well under the free daily allowance, and no request is refused for a cap

#### Scenario: A write just before host loss
- **WHEN** a registration commits and the host is lost a few seconds later
- **THEN** the registration is in the replica, as before this requirement

#### Scenario: The replicator restarts
- **WHEN** the replicator restarts during the day, for a deploy or a reboot
- **THEN** it learns its position from the bucket and resumes replicating without waiting for a cap to reset

### Requirement: Replica retention is enforced in practice
Files older than the retention window SHALL actually leave the bucket, including any history that
accumulated while retention could not run. Retention that is configured but blocked keeps deleted
personal data restorable indefinitely, so its enforcement is verified on the bucket, not only on
the configuration. The window bounds what can be restored. Pruning runs once a day and the
provider deletes a hidden version on its own daily pass, so raw bytes may outlive the window by
those two cadences (about two days), never longer.

#### Scenario: History older than the window
- **WHEN** the retention window and one pruning cycle have elapsed since a file was retired
- **THEN** listing the bucket shows no visible file older than the window, and its hidden version
  is gone after the provider's next lifecycle pass

#### Scenario: Nothing restorable past the window
- **WHEN** a row was deleted longer ago than the retention window
- **THEN** no snapshot in the bucket predates its deletion, so no restore can bring it back

### Requirement: A replica alarm reaches a person
Every dead-man's switch the host reports to SHALL notify a channel the owner reads. Its delivery
SHALL be proven by a deliberate failure, not inferred from the monitoring service's configuration.
An alarm that fires into an unread channel is indistinguishable from no alarm. The replica check
failed daily for 46 days that way.

#### Scenario: The replica check fails
- **WHEN** `check-replica.sh` reports a failure
- **THEN** the owner receives a notification the same day

#### Scenario: A test failure
- **WHEN** a check is made to fail on purpose
- **THEN** the owner confirms the notification arrived before the check is relied on

