## REMOVED Requirements

### Requirement: A call list names who is wanted next
**Reason**: Pools are entered from paper after they were fenced, so the floor cannot tell a pool that is being fenced from one that has not started. The list would keep calling fencers who are already on the piste (owner, 2026-12-31).
**Migration**: None. Each pool's wave, piste and planned start stay on the `pools` tab, on its sheet and in the fencer's itinerary (`floor-public`).

### Requirement: Pools report progress
**Reason**: The moments say when results were entered, not when the pool was fenced, so they cannot be compared with the plan as slip (owner, 2026-12-31).
**Migration**: What remains is "Pools report progress to the planner alone".

## ADDED Requirements

### Requirement: Pools report progress to the planner alone
A pool starts when its first bout is recorded and ends when its last bout is recorded.
These moments SHALL be reported to the planner, as frozen activities for re-planning.

**No slip.** They are when results were entered, not when the pool was fenced. The floor SHALL
NOT compare them with the planned times, for the organizer or for the public.

#### Scenario: A sheet entered after the pool
- **WHEN** Sabre pool 2 was planned to start at 10:00 and its whole sheet is entered at 10:50
- **THEN** no screen states Sabre as late, and a re-plan keeps pool 2 on its piste at 10:00
