# fencing-time-export Specification

## Purpose
Let the organizer carry the tournament into Fencing Time as one file: whom its events list, how each is seeded and which weapon it takes, and what is stated about a fencer or left empty.

## Requirements

### Requirement: The tournament leaves as a Fencing Time file
The Export phase SHALL offer a download of the tournament as one Fencing Time file
(`.ftx4`), named for the tournament's slug, to whoever has access to its console. The file
SHALL hold the tournament's name, city and date, and an event for every individual
discipline with somebody to list, in the tournament's order and under the discipline's
name. Team disciplines SHALL be left out.

The action SHALL be absent on a tournament with no individual discipline. An export that
would list nobody SHALL be refused with a stated reason.

#### Scenario: Two disciplines, one file
- **WHEN** an organizer exports a tournament with fencers in Sabre Open and Sword & Buckler Open
- **THEN** one file is downloaded with two events under those names

#### Scenario: A team discipline is left out
- **WHEN** the tournament also has a team discipline
- **THEN** the file has no event for it

#### Scenario: Nobody to list
- **WHEN** the export is asked for with active only and nobody has paid
- **THEN** it is refused with a reason saying there is nobody to export

### Requirement: The file lists whom the tabs list above the line
Each event SHALL list the fencers its discipline tab shows above the capacity line under
the same active-only switch, which does not reach a free discipline (`export-tables`,
Every tab filters to the paid). Fencers in the queue, and those past the capacity where the
tournament has no queue, SHALL be left out. A deleted row SHALL be left out.

A person entered in several disciplines SHALL be one fencer of the file entered in each.
Everybody SHALL be listed as absent, for the check-in desk to mark.

#### Scenario: The switch narrows the file
- **WHEN** the organizer has switched to active only and exports
- **THEN** the file lists the paid only

#### Scenario: The queue stays out
- **WHEN** a discipline has 16 seated fencers and 3 in its queue
- **THEN** its event lists 16

#### Scenario: One person, two events
- **WHEN** a fencer is entered in both disciplines
- **THEN** the file holds that fencer once and both events refer to them

#### Scenario: A free discipline is not narrowed
- **WHEN** the switch is on active only and one discipline's entry is free
- **THEN** its event lists everyone seated in it, and the priced disciplines' events the paid only

### Requirement: Each event is seeded as Squire seeds
Each event SHALL be seeded from a point list of its own, in which a fencer's rank is their
place in the discipline's seeding order: by the rating the console states, an organizer's
correction included. Equal ratings SHALL share a rank, and a fencer with no rating SHALL
rank last.

#### Scenario: Two seedings of one person
- **WHEN** a fencer is rated first in one discipline and fifth in another
- **THEN** each event ranks them by its own list, first and fifth

#### Scenario: A corrected rating seeds
- **WHEN** the organizer corrects a fencer's rating to the highest in the discipline
- **THEN** the file ranks that fencer first

### Requirement: The organizer settles each event's weapon
Fencing Time knows three weapons. Before the download a dialog SHALL list the individual
disciplines, each with a choice of Epee, Foil and Saber, and each event SHALL carry the
weapon chosen. The choice offered SHALL be Saber for a sabre discipline, Foil for any
other women's discipline and Epee for the rest. The choice SHALL NOT be stored. An export
that fails SHALL leave the dialog open with the choices made.

#### Scenario: The offered weapons
- **WHEN** the organizer opens the dialog on a tournament with Longsword Open, Longsword Women and Sabre Open
- **THEN** it offers Epee, Foil and Saber in that order

#### Scenario: A changed weapon
- **WHEN** the organizer changes Longsword Women to Epee and downloads
- **THEN** that event's weapon in the file is Epee and its seeding is still its own

### Requirement: The file states what Squire knows about a fencer
A fencer SHALL carry their name, club, country as a sporting code and HEMA Ratings ID, the
club and country being those the export tables state. Gender SHALL be stated for those
entered in a women's or a men's discipline and left empty otherwise. What Squire does not
know SHALL be left empty and never invented.

#### Scenario: A sporting code
- **WHEN** a fencer's nationality is DE
- **THEN** the file states GER

#### Scenario: Gender from a women's discipline
- **WHEN** a fencer is entered in an open and in a women's discipline
- **THEN** the file states them as female, and an open-only fencer with no gender
