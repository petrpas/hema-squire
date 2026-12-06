## Context

Tiers already work as separate disciplines that share a classification
(`discipline-identity` D5). Today their conditions can only go in the
tournament-wide free-text qualification statement (`tournament-admin`). That
statement is informational and is presented in the detail's entry fact
(`DetailFacts.tsx`).

The draft `openspec/tiers.md` designed declaring, evaluating and marking
together. On 2026-12-06 the owner split it. This change covers declaring and
showing. Evaluating and marking come later and start from that draft.

The owner's decisions for this change (2026-12-06):

- The bounds are half-open, so two tiers cut at one number do not overlap.
- A fourth feature, "Kvalifikační kritéria", goes in "Rozšiřující možnosti". It
  has an [i] hint, and when it is off the criteria disappear for the fencer
  too.
- Criteria are entered in a dedicated popup. It offers a list of conditions
  picked from options, and free text.
- The popup is offered on every discipline. HEMA Ratings options appear only
  where they can be measured.
- One sentence serves both the organizer and the fencer. It sits on its own
  line below the ruleset line. Example: "Kvalifikace: HEMA Rank … a bez medaile
  na turnaji o 30 a více lidech".
- Vocabulary: "alespoň / pod" for rating, "v top / mimo top" for rank. Never
  "nad".
- The entry fact reads "Kvalifikace podle disciplín" (option b).

Facts in the code this design rests on:

- `Discipline` (`models.py:734`) has no criteria.
- `DisciplineOut` is shared by the console answer (`TournamentOut`) and the
  public detail (`schemas.py:1096`).
- The Setup preview renders the console answer through the same
  `DisciplinesInfo` the detail uses.
- `hr_sync.category_keyword(tournament, code)` resolves a discipline's HEMA
  Ratings category from the override map or `DEFAULT_CATEGORY_KEYWORDS`, which
  holds steel only. The frontend does not know the keywords. It knows only
  `UNRATED_WEAPONS`.
- `TournamentFeaturesIn` carries four stored flags (three features and
  payments) in one request.
- The export document is at `SCHEMA_VERSION = 24`.
- `DisciplinesSection.tsx` is 699 lines.

## Goals / Non-Goals

**Goals:**

- The organizer declares each discipline's conditions:
  - measurable ones by HEMA Rating or HEMA Rank
  - anything else as free text
- One sentence, identical for organizer and fencer, presented beside the
  discipline wherever a fencer chooses or reads about it.
- The structure is one that the checking change can evaluate without migrating
  any meaning.

**Non-Goals:**

- Any evaluation of a registration against the conditions. That includes any
  marking, refusing, warning or mail.
- Any HEMA Ratings request.
- Mutually exclusive disciplines. That is the owner's separate, later change.
- Conditions on a team as a whole, measured by HEMA Ratings.
- A condition measured in a category other than the discipline's own.
- OR between conditions. Conditions are a list read as "and".
- The sentence in the confirmation mail, the fencer's summary, cards, rosters or
  exports.

## Decisions

### D1. Conditions are rows of their own table

```
discipline_criteria
  id            pk
  discipline_id fk → disciplines.id, ON DELETE CASCADE, indexed
  ordinal       int          -- order within the discipline
  kind          str(20)      -- enum CriterionKind: hr_rating | hr_rank | text
  bound         str(10) null -- enum CriterionBound: reaches | short_of; null for text
  threshold     int null     -- null for text
  text          str(200) null -- null for hr_*
```

A CHECK constraint ties the columns to the kind. `hr_*` has `bound` and
`threshold` set and `text` null. `text` has the reverse.

**Why a table:**

- Each row has invariants. A JSON blob would make the schema validate one
  structure and the migration constrain nothing.
- The checking change will read the rows next to the ratings.
- The `tiers.md` D1 arguments still hold.

**Why not four nullable columns on `disciplines`** (`min_rating`, `max_rating`
and so on): free text and ordering do not fit them. The owner also asked for a
general structure the organizer picks from. A new metric later is a new enum
value plus its strings, not two columns on every discipline.

**Why whole-number thresholds:** organizers write 1000 and 1400, never 1399.5.
HEMA Ratings ratings carry decimals, but a threshold does not need them. An
integer also displays as typed, never as "1400.0".

### D2. Half-open bounds, named by what they mean for either metric

`reaches X` and `short_of X` are metric-neutral:

| | reaches X | short_of X |
|---|---|---|
| `hr_rating` (higher is better) | rating ≥ X | rating < X |
| `hr_rank` (lower is better) | rank ≤ X | rank > X |

Two tiers cut at one number, `reaches 1400` and `short_of 1400`, partition the
fencers. That is the owner's 1.1.

**Alternative rejected:** the inclusive `at_least` / `at_most` of `tiers.md`
D1. Both tiers would contain the fencer at exactly the boundary, which for a
rank is a real person (the 300th). The organizer would have to type 301 to
avoid it.

How an unrated fencer reads (rating 0, rank +∞) is the checking change's
concern. The half-open bounds are compatible with it: the fencer passes
`short_of` on both metrics and fails `reaches` on both.

### D3. Validation lives in one backend function, mirrored in the dialog

`qualification.validate(tournament, kind, taxonomy_code, criteria)` raises a
field error naming the condition's index. It enforces:

- `hr_*` is accepted only when `kind == individual` and
  `hr_sync.category_keyword(tournament, code)` is not None. Otherwise
  `qualification_needs_rating_category`.
- At most one condition per `(kind, bound)` among `hr_*`:
  `qualification_repeated_bound`.
- A range must be non-empty: `qualification_empty_range`.
  - rating: `reaches A` with `short_of B` needs A < B
  - rank: `reaches A` (top A) with `short_of B` (outside top B) needs B < A
- Threshold ranges:
  - rating 1 to `QUALIFICATION_RATING_MAX` (5000)
  - rank 1 to `QUALIFICATION_RANK_MAX` (100000)
- Text is 1 to 200 characters after trimming.
- At most `QUALIFICATION_MAX_CONDITIONS` (8).

The bounds live in `constraints.py` and its `constraints.ts` mirror. The dialog
checks the same rules (the spec requires it to state a refusal before confirm).
The server stays the authority.

It runs on every discipline create and patch. That includes a patch that
changes only the kind or weapon while stored conditions stay, since a stored
`hr_*` on a discipline that becomes a team or a knife must refuse the save
(spec: Changing the weapon under a rating condition). Restore calls the same
function (D9).

### D4. What is in force is decided once, in the backend

`qualification.in_force(tournament, discipline)` returns:

- `[]` when `feature_qualification` is off;
- otherwise the stored conditions, less any `hr_*` whose discipline no longer
  maps to a category.

The second case arises only from a category-map override changed through the
API. The console does not offer that edit.

**Every `DisciplineOut` carries `qualification` = in force**, in the console
answer and the public answer alike. As a result:

- The public detail, the registration form and the Setup preview read one list
  and cannot disagree.
- A fencer's client never receives a condition that is not in force
  (`public-browsing`: withheld by absence).
- The dialog reads the same list. Setup offers the dialog only while the
  feature is on, which is exactly when in force equals stored (bar the API-only
  case).

**Writing.** `DisciplineIn.qualification: list[CriterionIn] | None = None`.
`None` leaves the stored conditions untouched. A list replaces them whole, in
the given order. The Setup row sends the list only when the dialog changed it.
Saving a row while the feature is off, or saving a row whose dialog was never
opened, therefore never clears anything.

**The console also needs the category.** `DisciplineOut.hr_category: str |
None` holds the resolved keyword, filled only by console construction sites
(the `identity_frozen` pattern). The public detail does not carry it, because
it withholds the HR category map.

**Alternative rejected:** send the stored conditions and let the frontend
filter by the flag. That would be two places deciding what is in force, and
the public answer would carry conditions a fencer must not be shown.

### D5. The feature is a fifth stored flag, presented as the fourth feature

The flag is `tournaments.feature_qualification`, boolean, server default
false. `TournamentFeaturesIn` gains it, so all five flags still travel in one
request.

The owner placed it among "Rozšiřující možnosti". It hides Setup controls like
the others, and it also withdraws the conditions from fencers, which none of
the others do (owner, 2026-12-06). The spec states this as a named exception
rather than bending the three features' invariant.

The off-warning counts disciplines carrying conditions and says they will
disappear for fencers. The existing warning says the opposite ("hiding
settings you are finished with"), so the qualification line carries its own
sentence.

The feature is not derived for tournaments that predate it. No tournament can
carry conditions before this change, so off is correct for all of them.

### D6. The sentence is built once, on the frontend

`qualificationSentence(criteria, t, lang)` in `src/qualification.ts`:

- "Kvalifikace: " (or "Qualification: ")
- then the conditions in stored order, joined by
  `new Intl.ListFormat(lang, {type: "conjunction"})`, which yields "A, B a C"
  in Czech and "A, B and C" in English
- thresholds in plain digits (`String(n)`, no grouping), as HEMA Ratings writes
  them
- free text as typed

One component, `QualificationLine`, renders it in all four places, so "the same
for organizer and fencer" holds by construction.

**Why the frontend:** the sentence is presentation in the reader's language.
No backend consumer needs it, since the mail does not carry it. The checking
change's rail card will reuse the same function.

**Wording, and why "nad" is avoided:** "HEMA Rank nad 1000" reads both as
"better than 1000th" and as "a rank number over 1000", which are opposites.

| | cs | en |
|---|---|---|
| rating reaches | HEMA Rating alespoň X | HEMA Rating at least X |
| rating short_of | HEMA Rating pod X | HEMA Rating below X |
| rank reaches | HEMA Rank v top X | HEMA Rank in the top X |
| rank short_of | HEMA Rank mimo top X | HEMA Rank outside the top X |

The category is not in the sentence (owner's example). The discipline's name
says the weapon, and the dialog names the category for the organizer.

### D7. The dialog and the Setup row

**`setup/QualificationDialog.tsx`**, a `Modal` (CLAUDE.md), has:

- one row per condition: a kind select (HEMA Rating, HEMA Rank, Volný text),
  then either a bound select plus a number input or a text input, then a ×
- "+ přidat podmínku" appending a free-text condition, or a rating condition
  where those are offered
- the category note, e.g. "Rating i rank se berou z kategorie HEMA Ratings
  'Longsword (Mixed & Men)'", where HEMA options are offered
- otherwise the reason only free text is offered
- the live `QualificationLine` preview
- Zrušit / Použít

Confirming stages the list into the row's draft, exactly as `DisciplineDialog`
stages identity. Saving the tab writes it.

**Why not inside `DisciplineDialog`:** that dialog owns exactly the fields that
freeze together (discipline-identity-modal D1). Conditions never freeze.

**The Setup subrow.** While the feature is on, the subrow of a discipline in
`DisciplinesSection` gains a qualification block below its param fields. It
shows either `QualificationLine` with an edit control, or a "+ kvalifikace"
control when there are none.

`DisciplinesSection.tsx` is already 699 lines. The subrow is split into its own
component (`setup/DisciplineSubrow.tsx`) as part of this change, per the
frontend convention. The qualification block lives inside it.

### D8. Presentation points

- **`DisciplinesInfo`** (detail and Setup preview): a second `detail-extra`
  line under the when, where and ruleset line, in the same class. It is present
  even when that first line is absent.
- **`RegistrationForm`**, individual rows: a child of `ChecklistRow` after
  `ScheduleLines` and before the free-places span.
- **`TeamEntries`**: beneath the roster bounds line.
- **`DetailFacts`**: when `qualification_open` holds and any discipline's
  `qualification` is non-empty, the entry fact reads
  `detail.qualificationByDiscipline`. Nothing is stored. Because
  `qualification` is in force only (D4), the feature flag needs no check here.
- **`IdentitySection`**: when the feature is on, the statement's hint gains the
  sentence pointing to the disciplines.

### D9. Export and restore

`SCHEMA_VERSION` goes to 25.

- **Export:** each discipline entry gains `qualification:
  [{kind, bound, threshold, text}]` in order. The tournament's feature list
  gains `feature_qualification`.
- **Restore:** builds the rows and runs `qualification.validate` per
  discipline. Any refusal refuses the document, matching how a malformed
  document is refused today.
- **Older documents:** a version below 25 restores with no conditions and the
  feature off, which is the value a new tournament takes.

## Risks / Trade-offs

- **[Conditions are stated, not checked]:** a fencer outside a tier can still
  enter it.
  → This is the state today with the free-text statement. The organizer checks
  by eye until the checking change lands. The spec says plainly that the
  conditions are a statement here.
- **[The feature breaks the features' "fencer sees no difference" rule]:**
  → It is stated as the one named exception in `tournament-features`, and
  `TournamentFeaturesIn`'s docstring changes to match. The capability's
  Purpose paragraph ("three features", "without exception") is rewritten when
  this change is archived (task 4.3).
- **[An organizer turns the feature off after fencers registered against the
  tiers]:**
  → The confirmation names the count and says that fencers will stop seeing
  the conditions.
- **[An identity edit before freezing leaves a rating condition on a
  knife]:**
  → The save is refused with the condition named. The row error says to remove
  it in the qualification dialog.
- **[English readers see a Czech free text]:** this is the same as the ruleset
  and every other organizer text. It is accepted.

## Migration Plan

One Alembic revision on top of `c4d8e2a6f1b3`:

- create `discipline_criteria` with its CHECK and the index on `discipline_id`
- add `tournaments.feature_qualification` (boolean, not null, server default
  false)

No data is backfilled. Rollback drops both.

The `floor` branch carries its own chain on the same parent. Whichever branch
merges second re-parents onto the other's head.

## Open Questions

- Reordering conditions in the dialog: they are kept in the order added. To
  reorder, the organizer removes a condition and adds it again. An up-arrow
  like the discipline rows' can follow if asked for.
