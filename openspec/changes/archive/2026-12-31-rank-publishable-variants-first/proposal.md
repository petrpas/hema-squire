## Why

The planner offers as its default a variant that the console then refuses to publish. On Na
Duel! 2026 the default ends at 18:48 with 24 shared fencers who do not fit outside the parallel
waves. Worse, that variant removes the best publishable one, which ends at 19:23, so the next
one offered ends at 20:11. The shortage is counted on each variant, but neither the choice of
variants nor their order takes it into account.

This change belongs to the floor context.

## What Changes

- **A variant with a shortage never removes one without.** The organizer always sees the best
  variants that can be published.
- **Variants with a shortage come last.** They stay in the list, since they show how much time
  the shared fencers cost, and their tab says "nejde publikovat".
- **"výchozí" always marks a variant that can be published.** Where every variant has a
  shortage, none is marked.
- **One rule for the shortage.** The variant's figure and the publishing gate count it the same
  way. Today, where a discipline's pools run beside the other's elimination alone, the figure
  says 0 and the gate refuses.

Not included: counting the overlap person by person. By capacity alone, all 24 would fit even
in the 18:48 variant, but the draws would have to read each other. That is a change of its own.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-planner`: a shortage decides which variants are kept and their order, and the rule for
  when a pair of disciplines is short is stated in full.
- `floor-plan`: which variant is the default, the note on a variant that cannot be published,
  and the gate refusing exactly the variants the planner reports as short.

## Impact

- **Backend:** `app/floor/engine/variants.py` (dominance, order, the shortage) and
  `obstacles` in `app/floor/planning.py`. No migration and no change to the API's shape.
- **Frontend:** the variant tabs in `src/floor/plan/` and the texts in `cs.json` and `en.json`.
- **Stored plans:** untouched. A working version with a shortage stays and is still refused
  until another variant is chosen.
