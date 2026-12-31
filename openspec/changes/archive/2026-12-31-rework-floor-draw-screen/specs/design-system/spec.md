## ADDED Requirements

### Requirement: The draw's marks
`tokens.css` SHALL define six muted mark colors for the highlight of the floor's draw
(`floor-draw`, One category is highlighted at a time). Each SHALL be less saturated than
`--stamp`. They SHALL NOT count as a second saturated color: `--stamp` remains the only one
(`Global prohibitions`).

**Where they are worn.** Only as the frame of a tile whose highlighted value is shared, in the
draw. They are never a text color or a background, and appear on no other screen.

**Telling them apart.** A mark is a color and a line style, solid, dashed or double, so there
are eighteen. Two marks next to each other in order SHALL differ in both. Each color SHALL reach
at least 3:1 on `--paper-raised`. The value a mark stands for is always written out, so a mark is
never the only carrier of a meaning.

#### Scenario: The marks stay in the draw
- **WHEN** any screen other than the floor's draw is inspected
- **THEN** none of the mark colors is used on it

#### Scenario: A mark without its color
- **WHEN** the draw with the club highlighted is seen without color
- **THEN** each club is still readable on its tile, and the first and the second mark differ in their line style
