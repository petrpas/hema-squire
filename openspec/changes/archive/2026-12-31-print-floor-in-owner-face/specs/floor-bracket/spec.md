## MODIFIED Requirements

### Requirement: Brackets print and report progress
The bracket SHALL print as PDF and PNG from the adopted elimination templates, as
recorded so far.
- **An individual discipline's sheet** states the elimination bout point target, where
  the format states one.
- **A team discipline's sheet** states the points per bout and the match total.

**Heading.** The heading SHALL keep to one line, set smaller where it is too long, never cut off.

**Pages.** A bracket of 8, 16 or 32 SHALL fit one A4 page and a bracket of 64 two, whatever the
length of the tournament's and the discipline's names.

**Progress.** Bout start and end moments SHALL be reported to the planner, as the pools
report theirs.

#### Scenario: A printed bracket shows results so far
- **WHEN** the organizer prints Sabre's bracket after the quarterfinals
- **THEN** the PDF shows the quarterfinal winners in the semifinal slots

#### Scenario: A team bracket states its points
- **WHEN** a team discipline with team sizes 3–5 states 5 points per bout and its bracket is printed
- **THEN** the sheet states 5 points per bout and a match total of 45

#### Scenario: A long heading stays on one line
- **WHEN** a team bracket of 16 states its points for the elimination and for the final and is printed
- **THEN** the heading is one line, and the whole bracket stands on one page
