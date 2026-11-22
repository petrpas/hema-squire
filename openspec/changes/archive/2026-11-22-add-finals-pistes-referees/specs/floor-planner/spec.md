## ADDED Requirements

### Requirement: Finals go on finals pistes
Where the segment or lane that lists a final or a third-place bout holds a finals piste
(`floor-setup`, Finals pistes), the bout SHALL be placed only on a finals piste there.
Where every finals piste there is busy, it waits for one; it never moves to another
piste (owner, 2026-11-22: the organizer marked it for a reason). Every other activity is
placed as before, finals pistes included.

**A lane without a finals piste.** Where the tournament has a finals piste but the lane
listing a discipline's finals holds none, those finals are placed as any other bout,
and the variant SHALL warn of it, naming the discipline and the segment. Leaving the
finals piste out of a lane is how an organizer exempts a discipline's finals (owner,
2026-11-22). Where the tournament has no finals piste, nothing is warned.

#### Scenario: The final waits for its piste
- **WHEN** piste A is the only finals piste of Finále, and Longsword's final and Sabre's final are both ready at 17:00
- **THEN** both are placed on piste A, one after the other, and no final is placed on another piste

#### Scenario: A lane without a finals piste is warned of
- **WHEN** piste A is a finals piste, and the lane "Rapír" of Finále lists Rapier's finals on pistes D and E only
- **THEN** Rapier's final is placed on D or E, and the variant warns that Rapier's finals in Finále are not on a finals piste

#### Scenario: Without finals pistes nothing changes
- **WHEN** no piste is marked finals
- **THEN** each final is placed at the earliest start any piste of its lane allows

### Requirement: Finals referees are taken first and spared
With "Plánovat rozhodčí" on, a finals referee of a discipline is an official who serves
it as "finálový" (`floor-setup`). The planner SHALL seat them:

- **First on their finals.** On a block of the discipline's final or third-place bout,
  a finals referee of the discipline comes before any other regular referee, for the
  main place among main referees and for a side place before the side-place rule. A
  reserve referee is still taken only where no regular one can be.
- **Spared before them.** In the least-loaded choice, a finals referee's minutes seated
  so far count twice, on every block. They are taken less often during the day, and
  tend to referee early and then get a pause.

**A block splits at the finals.** A block SHALL NOT join a final or third-place bout
with the bouts before it, so the finals are staffed on their own (`floor-officials`).

**What the variant carries.** For each finals referee and each discipline they are
"finálový" for: the minutes they are seated before that discipline's final starts, and
the pause between their last seat before it and its start.

#### Scenario: A finals referee leads the final
- **WHEN** Eva and Karel are free main referees, and Eva is "finálový" for Sabre
- **THEN** Eva takes the main place of Sabre's final

#### Scenario: A finals referee is spared
- **WHEN** Eva ("finálový" for Sabre) and Karel are free regular Sabre side referees, Eva has refereed 40 minutes and Karel 60
- **THEN** the next Sabre pool's side place goes to Karel, since Eva's 40 minutes count as 80

#### Scenario: The finals stand apart
- **WHEN** Sabre's semifinal and final follow each other on piste A within the pause
- **THEN** they are two blocks, and the final's referees are chosen for the final
