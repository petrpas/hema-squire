## Why

Organizers run tiers of one weapon, such as Longsword Basic and Longsword Elite, as separate disciplines (`discipline-identity` D5). Today they can say who belongs in which tier only in the tournament's free-text qualification statement. That is one sentence for the whole tournament, and it sits away from the disciplines. A fencer choosing between two longsword rows on the form sees no condition next to either.

The owner explored tiers on 2026-12-04 and 2026-12-06 (draft `openspec/tiers.md`) and split the work in two. **This change** lets the organizer declare each discipline's conditions and shows them to everyone in one sentence. A later change will check registrations against the conditions and mark the ones that do not meet them.

## What Changes

- **A fourth feature, "Kvalifikační kritéria".** It goes in "Rozšiřující možnosti" beside the schedule, team and extra-services features, with a hint that names tiers by HEMA Ratings as the example. It is off for every tournament until the organizer turns it on.
  - Unlike the other three, turning it off also hides the criteria from fencers. This is a named exception to `tournament-features`' rule that a feature changes nothing a fencer experiences (owner, 2026-12-06).
  - The stored criteria are kept, and they come back when the feature is turned on again.
- **A discipline carries an ordered list of conditions**:
  - HEMA Rating `alespoň X` / `pod X`
  - HEMA Rank `v top X` / `mimo top X`
  - free text, for conditions Squire cannot measure ("bez medaile na turnaji o 30 a více lidech")

  The bounds are half-open, so two tiers cut at one number split the fencers cleanly: nobody falls in both and nobody falls in neither. HEMA Ratings conditions are accepted only on an individual discipline whose weapon has a HEMA Ratings category. Free text is accepted on any discipline.
- **Entry happens in a dedicated dialog**, opened from the discipline's row in Setup. The dialog names the HEMA Ratings category the figures come from and previews the sentence the fencer will read.
- **One sentence, the same for the organizer and the fencer**: `Kvalifikace: HEMA Rating pod 1400, HEMA Rank mimo top 300 a bez medaile na turnaji o 30 a více lidech`. It appears in these places:
  - on the Setup row
  - in the Setup preview
  - on the public detail, as its own line below the time, place and ruleset line
  - on the registration form, under the discipline's row
- **The entry fact reads "Kvalifikace podle disciplín"** on the public detail when the tournament is open to everyone but some discipline carries criteria. "Otevřeno pro všechny" would otherwise be untrue there.
- **The export document (v25) carries the criteria.** An older document restores with none.
- **Nothing is checked.** No registration is refused, flagged, moved or mailed because of the criteria. The confirmation mail is unchanged.

## Capabilities

### New Capabilities
- `qualification-criteria`: covers
  - what a discipline's qualification condition is: its kinds, half-open bounds, ordering and validity
  - where each kind is accepted
  - how the conditions are entered
  - the one sentence they read as
  - where that sentence is presented
  - that in this capability the criteria are a statement and change no registration

### Modified Capabilities
- `tournament-features`:
  - three flags become four
  - the qualification feature is the named exception to "changes nothing a fencer experiences"
  - turning it off is warned as withdrawing the criteria from fencers
  - a new requirement says what the feature governs
- `tournament-admin`: the qualification statement is presented as "qualification by discipline" when it is open and some discipline carries criteria in force, and its hint points to the disciplines.
- `data-export`: the canonical document carries each discipline's criteria. An older document restores with none and with the feature off.

## Impact

- **Migration**: a new table `discipline_criteria` and a column `tournaments.feature_qualification`, default false. No backfill.
- **Backend**:
  - a `qualification` module for validation and for which criteria are in force
  - schemas: `CriterionIn/Out`, `DisciplineIn/Out.qualification`, the console's `hr_category`, and `feature_qualification` in the features request and the outputs
  - the discipline create and patch routes
  - the features route
  - every `DisciplineOut` construction site
  - `export_json` (schema 24 → 25)
  - `account_deletion.COLUMN_HANDLING`
  - `constraints.py` and its mirror
- **Frontend**:
  - `TournamentSettingsDialog` (the fourth feature and its warning)
  - a new `setup/QualificationDialog.tsx` (Modal)
  - the subrow of a discipline in Setup, split out of `DisciplinesSection.tsx`
  - one sentence helper and component, used by `DisciplinesInfo`, `RegistrationForm`, `TeamEntries` and Setup
  - `DetailFacts`
  - the `IdentitySection` hint
  - `cs`/`en` strings
- **Unchanged**: no new dependency, no HEMA Ratings request, no mail change. Seating, pricing and the lifecycle are not touched.
- **Relation to `openspec/tiers.md`**: that draft stays as the starting point for the checking change. Its D1 (storage) and D8 (wording) are superseded here.
