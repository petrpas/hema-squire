# floor-public Specification

## Purpose
TBD - created by archiving change add-floor-results. Update Purpose after archive.
## Requirements
### Requirement: The public program is the published plan by discipline
For a published tournament with a published floor plan, the public SHALL be able to read
a program:
- **per day,** the segments of its skeleton in order, each with its name and planned
  start. The start is the published plan's. Lanes are not shown, and neither are
  slack, idle time or a segment's bounds;
- **per discipline:**
  - the days it is held on;
  - the planned times of its pools and elimination rounds, in the tournament's
    timezone.

**What it never shows:**
- the working plan;
- officials;
- check-in state;
- how far the day runs behind or ahead of the plan;
- anything about payments.

#### Scenario: The working plan stays private
- **WHEN** the organizer has a working version that differs from the published one
- **THEN** the public program shows the published version only

#### Scenario: Ceremonies are on the program
- **WHEN** the published plan has Zahájení at 09:00 and Vyhlášení šavle at 15:40
- **THEN** the public program lists both with those times, among the day's other segments

### Requirement: A fencer sees their own itinerary
A signed-in fencer who is a person on the tournament's floor SHALL see their itinerary
on the tournament's detail page:
- each pool they are drawn into, with piste and planned time;
- each bracket bout they are seeded or advanced into, with piste and planned time.

**How the fencer is found.** The fencer is matched to their floor person by their
registration's row id, through the office adapter.

**Nobody else's.** The itinerary is visible to that fencer only.

#### Scenario: An itinerary after the draw
- **WHEN** a signed-in fencer drawn into Sabre pool 3 on piste 2 at 10:00 opens the tournament
- **THEN** their itinerary lists Sabre pool 3, piste 2, 10:00

### Requirement: The detail page carries the tournament day once there is one
A published tournament's detail page SHALL offer a "Program" tab from the floor once a
floor plan is published, and SHALL NOT show it before then. Its "Výsledky" tab is Board's
(`board-publication`), and the floor adds nothing to it.

**Where the content comes from.** The content is the floor's public answer
(`floor-public`). The detail page renders it and restates none of its rules.

#### Scenario: No program before publication
- **WHEN** a published tournament has no published floor plan
- **THEN** its detail page offers no "Program" tab
