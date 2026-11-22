## Why

Floor Setup was laid out before referee planning and the finals pistes and referees
existed (add-referee-planning, add-finals-pistes-referees). Its screens no longer match
what the planner reads. "Hlavní rozhodčí" is one tick per person, while main referees
are really chosen per discipline. "Šermuje jako" is asked of every referee, even on a
tournament where no referee fences. Referees per bout read as one number, though the
planner always seats one main referee and fills the rest with side referees. Hints sit
in the page as running text. Several fields are smaller than the text around them, and
the "Finálová" and "Použití" columns are not explained.

This change belongs to the floor context only. It touches floor Setup, the floor
planner and the officials assignment, and nothing in the office.

## What Changes

- **Rozsah.** The ticks are nested as they depend on each other:

  ```
  Plánovat rozvrh [i]
    Vícedenní turnaj
    Plánovat rozhodčí
      Šermující rozhodčí [i]
  ```

  The hints move into `[i]` markers (`HelpHint`) and no longer stand in the page.
  - **New tick "Šermující rozhodčí".** It sits under "Plánovat rozhodčí", is
    available only with it on, and is off by default.
  - **Off means** "Šermuje jako" is not asked, and the planner and the officials
    assignment do not read the link: no one is kept off a piste because they fence,
    and the link gives no club. Stored links are kept.
  - **Migration.** The tick is turned on only for tournaments where some official
    already has a link.
- **Rozvrh.** An `[i]` beside "Turnajové dny" says how another day is added: tick
  "Vícedenní turnaj" on Rozsah and save it. This is the answer to "jak se přidává další
  den?", because the button appears only once the tick is saved.
- **Disciplíny.**
  - The team stages note and the team elimination's contents are set in the body font
    size, as is Bodové hranice. The point fields are narrower.
  - The team field "Počet bodů na střet" is renamed "Počet bodů na střet v eliminaci".
    No new field is added.
  - "Rozhodčí na zápas" reads, per stage, "1 hlavní + [n] vedlejší". The main referee
    is stated, not asked, and only the side count is a field. The stored count stays
    1 + n.
  - "Očekávané trvání zápasů" sits beside "Rozhodčí na zápas" where both are shown.
- **Rozhodčí.**
  - "Šermuje jako" is shown only with "Šermující rozhodčí" on.
  - **BREAKING (data):** The person-wide "Hlavní rozhodčí" tick is removed. Main
    becomes per discipline. The disciplines dialog asks a role per discipline: ne /
    vedlejší / hlavní / finálový. Beside the role is a "rezerva" tick, available with
    vedlejší or hlavní, so a reserve may still lead a piste. Finálový is hlavní and
    more.
  - **Migration.** Today's person-wide value is copied into each served discipline.
  - The row's "Upravit" and "Odebrat" become small icon buttons, as the pistes' rows
    have.
- **Planše.**
  - An `[i]` beside "Finálová" says what it means: the final and the third-place bout
    go only on such a piste.
  - **The column "Použití" is removed, and so is the note on free pistes.** Setup
    keeps a waterfall order: it states the facts the Plan tab builds on, and shows
    nothing the Plan tab derives from them. Where a piste is used is read on the Plan
    tab's skeleton.
  - Removing a piste that a segment lists is still refused, naming the segments.
- **Parametry.** Each parameter has a line under it saying what it does.
- **Planner and assignment.** The main place goes only to an official who is main for
  the block's discipline. The fencing check and the club are read only with "Šermující
  rozhodčí" on.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `floor-setup`: these requirements change:
  - Scope gains "Šermující rozhodčí", nesting and hints in `[i]`.
  - Days state how a day is added.
  - Formats state 1 main + n side, and the renamed team points label.
  - Officials: main is per discipline, with a role and a reserve tick; "Šermuje jako"
    is shown only with the new tick; icon row actions.
  - Pistes: "Finálová" explained; the "Použití" column and the free-piste note
    removed (waterfall: Setup shows no plan-derived data).
  - Parameters: each has an explanation line.
- `floor-planner`: the problem carries main per discipline, and the fencing link only
  with "Šermující rozhodčí" on. The main place goes to one who is main for the block's
  discipline.
- `floor-officials`: the same two changes in the hard constraints and in "The main place
  takes a main referee".

## Impact

- **Backend:**
  - `app/floor/models.py`: `FloorSettings.fencing_referees`;
    `FloorOfficialDiscipline.main`; `FloorOfficial.main` dropped.
  - A new migration, `floor_0015`.
  - `schemas.py` (`ScopeIO`, `ServesIO`, the official IO, `PisteOut.uses` and
    `PisteUseOut` dropped).
  - `setup.py` (scope rules, officials save and read, pistes read, `effective`).
  - `officiating.py`, `planning.py`.
  - `engine/model.py`: `Official.main` becomes the set of disciplines where they are
    main; `officials.py`, `schedule.py` and `sensitivity.py` follow.
- **Frontend:**
  - `floor/setup/`: `ScopeTab`, `ScheduleTab`, `FormatFields`, `PointsFields`,
    `OfficialsTab`, `ServesDialog`, `PistesTab`, `ParamsTab`, and `shared.tsx`
    (`SectionCard` hint).
  - `floorApi.ts`, `i18n/cs.json` and `en.json`, `index.css`.
- **Tests:** `tests/floor` (setup, officials, planner engine fixtures), and
  `floorSetup.test.tsx`.
- **No office module is touched**, and no import crosses the floor boundary.
