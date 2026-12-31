## MODIFIED Requirements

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
