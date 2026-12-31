## MODIFIED Requirements

### Requirement: Announcing the draw is a gate
"Vyhlásit los" SHALL freeze the discipline's pools: who is in which pool, the pool's
piste and its wave. It SHALL also pin the pools for the planner, as the draw gate's pin.

**Requirements.** Announcing requires the discipline's check-in to be closed.

**Reopening.** Reopening the draw lists what it invalidates (printed pool sheets). It is
refused while any of the discipline's bouts has a result.

#### Scenario: The draw needs a closed check-in
- **WHEN** the organizer tries to announce Rapier's draw while Rapier's check-in is open
- **THEN** the announcement is refused, and links to check-in

### Requirement: A pool's number is its plan's number
A drawn pool SHALL carry the number the published plan gave the pool at its place, the number
Rozvrh shows. The number belongs to the place and not to its fencers.

#### Scenario: Twelve pools
- **WHEN** a discipline's published plan has twelve pools and its draw is made
- **THEN** the pool on the piste and at the start where Rozvrh shows number 10 is pool 10 in the draw and on its sheet
