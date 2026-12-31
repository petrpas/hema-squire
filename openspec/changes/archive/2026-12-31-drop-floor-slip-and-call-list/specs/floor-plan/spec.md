## MODIFIED Requirements

### Requirement: Re-planning is asked for and never automatic
The floor console SHALL never change the working or published plan on its own.

**What starts it.** "Přeplánovat" SHALL build a new working version from the current
state. It is an action of the `plan` tab's operations panel. The current state is:
- the existing pins;
- every activity that has started, frozen where it stands;
- every segment that has started, frozen at its start;
- Setup as it now stands, skeleton included.

Reserve pistes follow the same rule as in a first plan (`floor-planner`). A piste that
no segment lists stays free. To bring it into a plan, the organizer lists it in a
segment in Setup and re-plans.

**Showing it.** The new version is shown on Rozvrh with its difference against the
published version. It reaches the floor only when published.

#### Scenario: Re-planning freezes the past
- **WHEN** the organizer re-plans at 11:00
- **THEN** every activity that started before 11:00 keeps its piste and start in the new working version, and so does the start of its segment

#### Scenario: A free piste joins by Setup
- **WHEN** piste 6 is listed by no segment, and the organizer lists it as regular in Eliminace SA and re-plans
- **THEN** the new working version may place Eliminace SA's remaining activities on piste 6
