## MODIFIED Requirements

### Requirement: Officials are assigned to blocks, not bouts
A block SHALL be one piste's run of consecutive activities of one discipline and one
stage, pools or elimination, in the published plan. Consecutive means no gap between
them longer than the format's pause between pools.

**What is assigned.** Each block SHALL be staffed with referees, as many as its
discipline's format states per bout for that stage. Assignment never splits a block,
with one exception. Where the published plan hands a fencing official's place over at
a pool-wave boundary (`floor-planner`, Referees are seated while activities are
placed), the block SHALL be two blocks at that boundary. Every official is a referee.
No other role is assigned (owner decision 2026-11-17).

**Rotation in pools.** With "Střídat rozhodčí ve skupinách" on (`floor-setup`), each pool
SHALL be a block of its own, however closely the next pool follows it on the piste.
Elimination and finals blocks are as above. The assignment starts from the planned
seats as it does with rotation off (The assignment starts from the plan), so each pool
keeps the referees the plan rotated onto it wherever no hard rule has changed.

#### Scenario: A wave is one block
- **WHEN** Longsword pools 1 and 5 run back to back on piste 2 in the same wave
- **THEN** they form one block, and the same referees are assigned to both

#### Scenario: The stage sets the count
- **WHEN** Sabre states one referee for pools and two for the elimination
- **THEN** each Sabre pool block is staffed by one referee and each elimination block by two

#### Scenario: A planned handover splits the block
- **WHEN** the published plan hands Jan Novák's place on piste 2 to Eva at Longsword's third wave
- **THEN** piste 2's Longsword pools are two blocks, the first two waves and the third, and each is assigned on its own

#### Scenario: With rotation, a pool is a block
- **WHEN** "Střídat rozhodčí ve skupinách" is on, and Longsword pools 1 and 5 run back to back on piste 2
- **THEN** they are two blocks, each assigned on its own, and each keeps the referees the published plan seated on it
