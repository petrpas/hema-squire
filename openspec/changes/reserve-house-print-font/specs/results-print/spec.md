## MODIFIED Requirements

### Requirement: The printout's look
The printout SHALL be typeset by Typst from a template carried in Squire, set in the
tournament's print face, GFS Neohellenic or Crimson Pro as `roster-print` decides it
("The print face follows the tournament's owner"), from the font files
`roster-print` carries. The output SHALL NOT depend on fonts installed on the host.

**The table.** The heading SHALL be bold, at 1.4 times the rows' size but never
larger than 19pt. The header row SHALL be bold and centred, with
one horizontal rule under it. The table SHALL have no frame, no vertical rules and no
other horizontal rules. No. SHALL be right-aligned, Nat. centred, Fencer and Club
left-aligned. A club or name too long for its column SHALL wrap within its row.

**The top four.** The rows placed 1 to 4 SHALL print their No. and Fencer in bold, as
the public results draw them (`board-publication`). Two rows sharing fourth are both
bold. On a team discipline every team's name SHALL print in bold, not only the top
four's; its place and its members' names SHALL NOT.

**Long names.** The heading's left and right thirds SHALL be of equal width, so the
centre words stand at the middle of the page. A tournament or discipline name too long
for its third SHALL wrap within that third, aligned to the heading's last line, and
SHALL NOT push into the centre.

**Data, not source.** The text the printout prints SHALL be data to the template and
never part of its source: a name, club, tournament or discipline name containing Typst
syntax SHALL print as the characters it is.

#### Scenario: The top four in bold
- **WHEN** a standing reads 1, 2, 3, 3, 5
- **THEN** the No. and Fencer of the first four rows print in bold, and the fifth row's do not

#### Scenario: A long tournament name
- **WHEN** the tournament is named "Mistrovství České republiky v historickém šermu 2026"
- **THEN** its name wraps onto a second line within the heading's left third, and Final Standings stays at the middle of the page

#### Scenario: Typst syntax prints as text
- **WHEN** a fencer's club is entered as `#set page(width: 1cm)`
- **THEN** the printout prints `#set page(width: 1cm)` in the club column and renders at its usual width

#### Scenario: The same on every host
- **WHEN** the printout is rendered on a host with neither GFS Neohellenic nor Crimson Pro installed
- **THEN** it is set in the tournament's print face

#### Scenario: Another organizer's standings
- **WHEN** a tournament whose owner is not on `house_font_owners` downloads its final standings
- **THEN** the printout is set in Crimson Pro, and its pages still hold 35 rows each, filled to their foot
