## MODIFIED Requirements

### Requirement: Announcing the draw is a gate
"Vyhlásit los" SHALL freeze the discipline's pools: who is in which pool, the pool's
piste and its wave. It SHALL also pin the pools for the planner, as the draw gate's pin.

**Requirements.** Announcing requires the discipline's check-in to be closed.

**Reopening.** While the draw is announced and no bout of the discipline has a result, `pools`
SHALL offer "Znovu otevřít los". Check-in stays closed.

**What reopening keeps.** The pools SHALL stay as they were announced, swaps included, and can
again be adjusted, redrawn and announced. This holds also where a new plan version was published
since the announcement. Redrawing then reads the new plan.

**Before confirming,** reopening SHALL list what it cancels:
- the printed pool sheets;
- the pools' pin for the planner;
- the pools in the fencers' itineraries (`floor-public`), until the draw is announced again;
- the marks "Nepokračuje" (`floor-pools`), where there are any.

**Recorded results.** Reopening SHALL be refused while any of the discipline's bouts has a
result. `pools` then states this in one line in place of the offer. A result recorded while the
confirmation is open refuses it with the same reason, and the draw stays announced.

**Closed pools.** Pools closed without any result SHALL refuse it too, until they are reopened on
`ranking` (`floor-pools`, Closing the pools is a gate).

#### Scenario: The draw needs a closed check-in
- **WHEN** the organizer tries to announce Rapier's draw while Rapier's check-in is open
- **THEN** the announcement is refused, and links to check-in

#### Scenario: One fencer is moved after the announcement
- **WHEN** Sabre's draw is announced, no bout has a result, and the organizer reopens the draw, swaps two fencers and announces it again
- **THEN** the pools differ from those announced first by that swap alone, their sheets print with the new fencers, and Sabre's check-in was closed all along

#### Scenario: What reopening cancels is said first
- **WHEN** one Sabre fencer is marked as "Nepokračuje" and the organizer chooses "Znovu otevřít los"
- **THEN** the confirmation lists the printed sheets, the planner's pin, the fencers' itineraries and the marks, and the draw stays announced until it is confirmed

#### Scenario: No reopening over a result
- **WHEN** one bout of Sabre's pool 2 has a result
- **THEN** `pools` at Sabre does not offer "Znovu otevřít los", and states that bouts already have results

#### Scenario: A result comes in during the confirmation
- **WHEN** the confirmation is open and someone else records a bout of Sabre's pools before it is given
- **THEN** reopening is refused because pool bouts already have results, and the draw and the result stay

#### Scenario: Reopening after a new plan
- **WHEN** Sabre's draw is announced, a new plan version is published, and the organizer reopens the draw
- **THEN** the pools stand as announced, and "Rozlosovat znovu" draws them by the new plan
