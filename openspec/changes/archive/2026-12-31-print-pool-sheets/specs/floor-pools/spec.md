## MODIFIED Requirements

### Requirement: Pool sheets list the bouts in order
Every announced pool SHALL have a sheet stating:
- its discipline and number;
- its piste and planned start, where a schedule is planned;
- the pool bout point target, where the format states one;
- its fencers, with a table for their scores and totals;
- its bouts, in the standard order for its size, with room for the score and a note.

**One order.** The bouts on the sheet SHALL be the pool's bouts as the console lists them, with
the same numbers and the same sides.

**Printing.** "Vytisknout skupiny" SHALL print the sheets of all the discipline's pools into one
PDF, ordered by the pools' numbers. It is offered once the draw is announced. A single pool's
sheet can be printed beside that pool, on its own.

**The pools for the wall.** That PDF SHALL open with a list of the discipline's pools, each with
its number and its fencers. It takes one page, and more only where the names would be too small
to read from the wall.

**Initials.** Each fencer's column in the score table SHALL be headed by their initials. Within a
pool no two columns SHALL have the same heading: fencers sharing initials get further letters of
the surname, and a number where those do not tell them apart.

**Sizes.** A sheet SHALL exist for every pool size a format allows, 3 to 10. Up to 8 fencers it
SHALL fit one A4 page, whatever the length of the tournament's, the discipline's and the
fencers' names. A pool of 9 or 10 takes two pages, the scores on the first and the bouts on the
second, each with the heading.

**Names.** A name too long for its cell SHALL be set smaller, never cut off.

**Language.** The sheet's own words are English.

#### Scenario: A pool of six has fifteen bouts
- **WHEN** a pool of six fencers is announced
- **THEN** its sheet lists fifteen bouts in the standard order for six

#### Scenario: Paper and console agree
- **WHEN** a pool of seven is announced and its sheet printed
- **THEN** bout 3 on the sheet names the same two fencers, on the same sides, as bout 3 in the console

#### Scenario: All sheets at once
- **WHEN** Longsword Open's draw of twelve pools of six is announced and the organizer follows "Vytisknout skupiny"
- **THEN** one PDF of thirteen pages opens: the list of the twelve pools, then their sheets from pool 1 to pool 12

#### Scenario: Two fencers share initials
- **WHEN** a pool holds Jan Novák, Jiří Němec and Eva Malá
- **THEN** their columns are headed "JNo", "JNě" and "EM"

#### Scenario: A lost sheet
- **WHEN** the organizer prints the sheet beside pool 3
- **THEN** the PDF holds pool 3's sheet and no list of the pools

#### Scenario: Nothing to print before the announcement
- **WHEN** Sabre's draw is made and not announced
- **THEN** "Vytisknout skupiny" is not offered

#### Scenario: A full heading on a full sheet
- **WHEN** a pool of eight is printed with a long tournament name, its piste, its start and a point target
- **THEN** its sheet is one page and lists all twenty-eight bouts

#### Scenario: A pool of nine
- **WHEN** a pool of nine is printed
- **THEN** its scores stand on one page and its thirty-six bouts on the next, both headed with the discipline and the pool's number

#### Scenario: The point target is on the sheet
- **WHEN** Longsword Open's format states 7 points for a pool bout
- **THEN** every Longsword Open pool sheet states the target of 7 points

#### Scenario: A sheet without a schedule
- **WHEN** "Plánovat rozvrh" is off and a pool is announced
- **THEN** its sheet states no piste and no planned start
