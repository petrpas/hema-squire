## ADDED Requirements

### Requirement: The finals referees' rest and the finals pistes are stated
With officials planned, a variant's figures SHALL state, for each finals referee and
each discipline they are "finálový" for, the minutes they referee before that
discipline's final and the pause before it: "Eva · šavle: 95 min před finále, pauza
70 min".

**Finals off a finals piste.** The figures SHALL also state each discipline whose
finals the variant places off a finals piste, with the segment (`floor-planner`, Finals
go on finals pistes).

#### Scenario: Finals off a finals piste
- **WHEN** a variant places Rapier's finals in Finále, whose Rapier lane holds no finals piste
- **THEN** the figures state that Rapier's finals in Finále are not on a finals piste

#### Scenario: A finals referee's rest
- **WHEN** Eva is "finálový" for Sabre, referees 95 minutes before Sabre's final at 17:00, and their last block before it ends at 15:50
- **THEN** the figures read "Eva · šavle: 95 min před finále, pauza 70 min"
