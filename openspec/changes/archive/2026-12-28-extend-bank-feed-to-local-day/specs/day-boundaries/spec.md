## MODIFIED Requirements

### Requirement: A date threshold is read on the clock its meaning names
Squire asks "what day is it" in many places, and the answer SHALL depend on what
kind of date is being compared, never on where the process happens to run.

**A date an organizer entered** — registration opens and closes, the seating
deadline, the team composition deadline, the early-bird cutoff and any
date-valued discount condition — SHALL be read as **the whole of that day in the
tournament's own timezone**. Such a date was typed while looking at a calendar
where the tournament is held, and it means what it says there.

**An operational window with nobody's calendar behind it** — the range a bank
feed is fetched over, which tournaments the lifecycle passes still walk, a feed
token's liveness check, and the boundary the public tournament listing splits on
— SHALL be read in **UTC**, except that the range the scheduler fetches a bank
feed over SHALL end on the later of today in UTC and today in the tournament's
timezone.

The local timezone of the server process SHALL NOT decide any boundary. It is
neither of the two meanings above, and it makes the same deployment answer
differently from a different `TZ`.

#### Scenario: An organizer's deadline is not a UTC day
- **WHEN** a tournament held in a zone ahead of UTC carries a deadline dated the 20th, and the moment being judged falls after midnight UTC on the 21st but before midnight where the tournament is held
- **THEN** the deadline has not yet passed

#### Scenario: The server's zone decides nothing
- **WHEN** the same tournament and the same moment are judged on a deployment whose process timezone is neither UTC nor the tournament's
- **THEN** the answer is the same as on any other deployment

#### Scenario: An operational window is fixed
- **WHEN** a bank feed is fetched, or the set of tournaments still running is selected
- **THEN** the window is bounded by the UTC day, or for the end of the scheduler's bank feed range by the tournament's day where that is later, whatever the process timezone

#### Scenario: A payment made just after local midnight
- **WHEN** a fencer pays before their window lapses, the bank dates the payment by a day that has begun where the tournament is held but not yet in UTC, and the scheduler's next pass runs after the window has lapsed
- **THEN** that pass fetches the payment and credits it, and the registration does not expire
