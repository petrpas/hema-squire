## RENAMED Requirements

- FROM: `### Requirement: The skeleton is validated in floor Setup`
- TO: `### Requirement: The skeleton is validated where it is saved`

## MODIFIED Requirements

### Requirement: The skeleton is validated where it is saved
The skeleton SHALL be saved from the Plan tab (`floor-plan`, The skeleton is edited on
the Plan tab). Saving a day's skeleton SHALL be refused, with the reason stated at the
field, for:
- a segment whose fixed duration or minimum is not a positive whole number of minutes,
  or whose minimum exceeds its maximum;
- a window whose earliest start is not before its latest end, or that lies outside
  the day;
- a window shorter than the segment's fixed duration or minimum;
- a segment with neither items nor pistes whose duration has neither a fixed value nor
  a minimum;
- a segment with items but without a regular piste in it or in each of its lanes;
- lanes that share a piste;
- a lane in a segment with a single lane.

**A fencing segment with nothing ticked yet.** A segment with pistes but no items is
kept with its pistes and takes only its minimum, zero where it has none. It is not a
ceremony, and needs no length.

**What is incomplete.** Each of the following SHALL be incomplete:
- a discipline item listed in no segment;
- an item whose last listing comes before the first listing of the item it follows.
  Eliminace follows Skupiny, or the source's Skupiny for a discipline that takes over,
  and Finále follows Eliminace;
- a lane with items but no regular piste.

**Where incompleteness counts.** It counts for the `plan` badge, not the `setup`
badge. The Plan tab names each incomplete point in Kostra's context box and marks the
segment it concerns on the timeline. Asking for variants and publishing are refused
while one stands.

#### Scenario: An item never listed
- **WHEN** Rapier's finals are listed in no segment
- **THEN** the `plan` tab carries a badge, the `setup` tab does not, and Kostra's context box names "Rapier — finále"

#### Scenario: An elimination before its pools
- **WHEN** Sabre's elimination is listed only in a segment that precedes every segment listing Sabre's pools
- **THEN** the Plan tab names Sabre's elimination as unable to follow its pools, and asking for variants is refused

### Requirement: A day's default skeleton follows its frame
A day that has no stored skeleton SHALL be offered a default, in this order:

| Segment | Length | Items |
|---|---|---|
| Kontrola zbraní a registrace | fixed 60 min | none |
| Zahájení turnaje | fixed 30 min | none |
| Skupiny | no bounds | every discipline's pools |
| Oběd | fixed 60 min, window 11:00–16:00 | none |
| Eliminace a finále | no bounds | every discipline's elimination and finals |
| Vyhlášení | fixed 30 min | none |
| Závěr turnaje | fixed 30 min | none |

Every piste is regular in each segment with items.

**Several days.** On a multi-day tournament every day without a stored skeleton is
offered the same frame. Items are ticked only where no day has a stored skeleton, and
then on the first day only. Elsewhere, Skupiny and Eliminace a finále are offered with
no items until the organizer ticks some. A default never moves a deadline away from a
stored day.

**An offer.** The offer is a default to edit and save, not a stored skeleton. It is
stored when variants are first asked for.

**What it never touches.** A stored skeleton SHALL NOT be replaced by the default.

#### Scenario: The default skeleton
- **WHEN** a one-day tournament with pistes A–D opens the Plan tab with no skeleton stored
- **THEN** the seven segments are offered in order, Skupiny holding every discipline's pools and Eliminace a finále every elimination and finals, on A–D

#### Scenario: Several days start from the first
- **WHEN** a two-day tournament with no skeleton stored opens the Plan tab
- **THEN** both days are offered the seven segments, and only Saturday's Skupiny and Eliminace a finále have items ticked

#### Scenario: A stored skeleton is kept
- **WHEN** Saturday has a stored skeleton and Sunday has none
- **THEN** Saturday shows its stored segments, and Sunday is offered the seven segments with no items ticked
