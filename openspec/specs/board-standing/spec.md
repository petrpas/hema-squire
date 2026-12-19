# board-standing Specification

## Purpose
Define persons and standings on Board: the normalized name that identifies a person across disciplines, person corrections that survive sources, the ordered standing with shared places and an unplaced list, ordering by hand, and the journal of every change.
## Requirements
### Requirement: A person is their normalized name
Board SHALL identify a person across its sources by their **normalized full name**:
- case and diacritics folded;
- whitespace collapsed;
- the words in sorted order, so "Novák Jan" and "Jan Novák" are one person.

The key SHALL be computed from the name the source carries, never from a corrected or HR
name. A person SHALL be one across the whole tournament: rows of several disciplines that
share a key are one person.

Board SHALL NOT deduplicate, match fuzzily or propose an HR identity.

#### Scenario: One person in two disciplines
- **WHEN** Longsword's source and Sabre's source both hold "Jan Novák"
- **THEN** Osoby lists one person, in both disciplines

#### Scenario: A corrected name keeps the person
- **WHEN** the organizer corrects "Jan Novak" to "Jan Novák"
- **THEN** the person keeps every other correction made under the old spelling

### Requirement: Person corrections apply everywhere and survive sources
On Osoby the organizer SHALL be able to correct a person's name, club and nationality,
and to set their HR ID by looking it up in the fighters index, filtered by their
nationality. Each correction SHALL be a rule (`edit-rules`) on the person. It applies to
that person's rows in every discipline, and survives every new source.

**The HR ID.** Setting an HR ID SHALL make the HR name the displayed name. The name the
source carried SHALL be kept beside it (`hr-integration`, Canonical naming).

**A correction that finds nobody.** A person rule whose person is in no current source
SHALL be listed on Osoby as having found nobody. It SHALL NOT be deleted silently. It
applies again if a later source brings the person back.

**Sources that disagree.** Where two disciplines' sources give a person different values
of a field that no rule corrects, Osoby SHALL state both.

#### Scenario: A nationality corrected once
- **WHEN** Franta fights Longsword and Sabre, and the organizer corrects his nationality CZ → SK on Osoby
- **THEN** both standings show SK

#### Scenario: An orphaned correction
- **WHEN** Franta's nationality was corrected and a new Longsword table no longer lists him, nor any other source
- **THEN** Osoby lists the correction as having found nobody

#### Scenario: An HR ID looked up by hand
- **WHEN** the organizer looks up "Jan Novak" and picks HR profile 10234 "Jan Novák"
- **THEN** the standing shows "Jan Novák", and "Jan Novak" stays visible as the source's name

### Requirement: The standing is an ordered list, the rest unplaced
Pořadí SHALL show, for the discipline chosen:
- **on the left,** the placed rows in order;
- **on the right,** the unplaced rows in alphabetical order.

A placed row MAY share the place of the row above. Places SHALL be numbered by standard
competition ranking: two fencers sharing third are followed by fifth.

**Who is not placed is not in the results.** An unplaced row SHALL NOT be published or
counted as a result.

#### Scenario: Shared third
- **WHEN** the fourth row shares the place of the third
- **THEN** both read 3, and the next row reads 5

#### Scenario: The no-show
- **WHEN** a roster source lists 24 fencers and the organizer places 22
- **THEN** the standing has 22 places, and the 2 remain on the right, not in the results

### Requirement: The organizer orders by hand
Pořadí SHALL offer these ordering actions:
- **Pick right → left:** selecting an unplaced row places it after the last placed row.
- **Up and down:** move a placed row one place up or down.
- **Share:** make a placed row share the place above, or stop sharing. The first row
  cannot share.
- **Unplace:** move a placed row back to the unplaced list.
- **Add a fencer:** a name, a club, a nationality and optionally an HR ID. The new row
  starts unplaced.
- **Drop the hand order:** delete every ordering rule of the discipline at once, after a
  confirmation that counts them.

Each action SHALL be a rule (`edit-rules`) on that discipline. Ordering rules SHALL be
dropped when a new source is loaded for their discipline (`board-sources`). A fencer
added by hand is an ordering rule and leaves with them.

#### Scenario: Picking a standing from the roster
- **WHEN** the organizer selects, on the right, Kříž, then Adámek, then Novák
- **THEN** the left reads 1 Kříž, 2 Adámek, 3 Novák, and none of them stays on the right

#### Scenario: Dropping the hand order
- **WHEN** the organizer drops the hand order of a roster-sourced discipline with 30 picks
- **THEN** the confirmation names 30, and afterwards every fencer is unplaced again

#### Scenario: A hand-added fencer
- **WHEN** the organizer adds "Eva Malá" and places her 7th
- **THEN** the standing holds her 7th, and deleting the add rule removes her from it

### Requirement: Board's changes are journaled
Every Board rule SHALL be journaled as `edit-rules` journals Office's: its creation and
its deletion, with actor, time and content. That includes the deletions caused by a new
source and by dropping the hand order. Osoby's operations panel SHALL show Board's
journal, newest first.

#### Scenario: A drop is journaled
- **WHEN** a new source drops 5 ordering rules
- **THEN** the journal lists 5 deletions, each by the organizer who loaded the source

