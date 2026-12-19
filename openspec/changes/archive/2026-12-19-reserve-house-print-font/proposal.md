## Why

Every printout Squire typesets (the discipline and team rosters of `roster-print`,
the final standings of `results-print`) is set in GFS Neohellenic, the face of the
owner's own events. Because every tournament on the deployment prints in it, the
face stops marking the owner's events. The owner wants to keep it for the events
they run and give every other tournament a neutral serif, Crimson Pro.

## What Changes

- Squire carries Crimson Pro (regular, bold, italic, bold italic, OFL) beside GFS
  Neohellenic in the printouts' font directory.
- A new deployment setting, `HEMA_SQUIRE_HOUSE_FONT_OWNERS`, lists the account
  addresses whose tournaments print in GFS Neohellenic. The list sits in the
  deployment's environment and never in the repository, which is public.
- Every printout is set in GFS Neohellenic when the tournament's owner (the single
  Tournament Owner, `owner_id`) has an address on that list, and in Crimson Pro
  otherwise. A tournament with no owner, an owner with no address, or an empty
  setting prints in Crimson Pro.
- Squire stores nothing. Each download decides the face anew, so past tournaments
  follow the rule from the next download, and a transferred tournament follows its
  new owner.
- The three Typst templates stop naming a font. They read the face from their
  input.
- No UI, no migration, no change to the export format.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `roster-print`: "The roster keeps its established look" now sets the roster in
  the tournament's print face (GFS Neohellenic for house tournaments, Crimson Pro
  otherwise) and no longer always in GFS Neohellenic.
- `results-print`: "The printout's look" now takes the same print face, chosen by
  the same rule.

## Impact

- `backend/app/typst/fonts/`: four Crimson Pro TTFs and their OFL licence added.
- `backend/app/typst/templates/discipline_roster.typ`, `team_roster.typ`,
  `results_page.typ`: the font comes from `sys.inputs`.
- `backend/app/typstprint.py`: the rule choosing the face, and the font passed into
  every compile.
- `backend/app/rosterprint.py`, `backend/app/board/printout.py`: take the face.
  Their callers in `routers/export_api.py` and `routers/board_api.py` pass it from
  the tournament.
- `backend/app/config.py`: the `house_font_owners` setting. `deploy/.env.example`
  documents it. The production `.env` needs the owner's address added at deploy.
- Tests for the rule and for both faces rendering on a host with neither face
  installed.
