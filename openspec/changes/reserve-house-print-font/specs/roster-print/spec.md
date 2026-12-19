## ADDED Requirements

### Requirement: The print face follows the tournament's owner
Every printout Squire typesets for a tournament (its rosters here, its final
standings in `results-print`) SHALL be set in one of two faces Squire carries:
**GFS Neohellenic**, the house face, or **Crimson Pro**, the face of every other
tournament.

A tournament SHALL print in the house face when its Tournament Owner's account
address is one of the addresses the deployment setting `house_font_owners` lists.
Squire SHALL compare addresses without regard to letter case or surrounding
whitespace. Every other tournament SHALL print in Crimson Pro. That includes a
tournament with no owner, one whose owner's account has no address, and every
tournament on a deployment whose setting is empty.

The face SHALL be decided at each download from the owner the tournament has at
that moment, and SHALL NOT be stored. A tournament transferred to another owner
prints in that owner's face from its next download, and a change to the setting
applies to every tournament, past ones included, once the deployment restarts.
The face SHALL NOT depend on who downloads the printout: a console team member of
a house tournament gets the house face, and the owner downloading from someone
else's tournament gets Crimson Pro.

The addresses SHALL live only in the deployment's configuration and SHALL NOT
appear in the repository.

#### Scenario: A house tournament
- **WHEN** the setting lists `owner@example.org` and that account owns the tournament
- **THEN** its rosters and its final standings print in GFS Neohellenic

#### Scenario: Another organizer's tournament
- **WHEN** the setting lists `owner@example.org` and another account owns the tournament
- **THEN** its rosters and its final standings print in Crimson Pro

#### Scenario: Letter case does not matter
- **WHEN** the setting lists `Owner@Example.org ` and the owner's address is `owner@example.org`
- **THEN** the tournament prints in GFS Neohellenic

#### Scenario: An empty setting
- **WHEN** the deployment sets no `house_font_owners`
- **THEN** every tournament prints in Crimson Pro

#### Scenario: The downloader does not choose the face
- **WHEN** a console team member who is not on the list downloads a roster of a tournament whose owner is on it
- **THEN** the roster prints in GFS Neohellenic

#### Scenario: A transferred tournament
- **WHEN** a house tournament is transferred to an owner not on the list
- **THEN** its next roster download prints in Crimson Pro

## MODIFIED Requirements

### Requirement: The roster keeps its established look
The roster SHALL be typeset by Typst from a template carried in Squire, set in the
tournament's print face ("The print face follows the tournament's owner") from font
files carried in Squire, in the layout the organizer's
existing `disciplines.typ` fixes: a bold title above a framed table, and
horizontal rules only under the header, under the last row in and under the last
row. The PDF SHALL be set on A4 pages, since it is printed, with the table's header
row repeated at the top of every page. The PNG SHALL be set on one page as tall as
its content, since it is posted. A team discipline SHALL be typeset from a template of its
own in the same layout, which adds a thin rule between one team and the next. The
output SHALL NOT depend on fonts installed on the host.

The text the roster prints SHALL be data to the template and never part of its
source: a name, club or team name containing Typst syntax SHALL print as the
characters it is.

The PNG SHALL be one image, however long the roster.

#### Scenario: Typst syntax prints as text
- **WHEN** a fencer's club is entered as `#import "x"`
- **THEN** the roster prints `#import "x"` in the club column and renders normally

#### Scenario: A team name prints as text
- **WHEN** a team is named `#set page(width: 1cm)`
- **THEN** the team roster prints that name in the team column and renders at its usual width

#### Scenario: A long roster is one image
- **WHEN** a discipline lists 60 fencers and the organizer downloads its PNG
- **THEN** one PNG holds all 60 rows

#### Scenario: A long roster prints on A4 pages
- **WHEN** a discipline lists 90 fencers and the organizer downloads its PDF
- **THEN** the PDF holds A4 pages, each opening with the header row

#### Scenario: The same on every host
- **WHEN** the roster is rendered on a host with neither GFS Neohellenic nor Crimson Pro installed
- **THEN** it is set in the tournament's print face
