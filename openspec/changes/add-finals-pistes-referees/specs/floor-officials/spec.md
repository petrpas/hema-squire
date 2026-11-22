## ADDED Requirements

### Requirement: The finals are their own blocks
A block SHALL hold either finals, the final and the third-place bout, or none of them.
Where a final or a third-place bout follows other bouts of its discipline on a piste,
it starts a new block.

#### Scenario: A semifinal and a final on one piste
- **WHEN** Sabre's semifinal and final run back to back on piste A
- **THEN** they are two blocks, each assigned on its own

### Requirement: Finals referees are preferred on their finals
On a finals block, an official who is "finálový" for its discipline (`floor-setup`)
SHALL be preferred to any other regular official: after the regular-before-reserve
rule, before the side-place rule, the planned seat and every softer penalty. In the
even-load penalty, a finals referee's minutes count twice.

#### Scenario: The finals referee keeps the final
- **WHEN** the final's block is re-run after the draw, and Eva, "finálový" for Sabre, is free
- **THEN** Eva holds a place on Sabre's final block
