## Context

Squire typesets three printouts with Typst: the individual discipline roster
(`discipline_roster.typ`), the flat team roster (`team_roster.typ`) and the final
standings (`results.typ` and `team_results.typ`, which share `results_page.typ`).
All of them name `"GFS Neohellenic"` in a `set text(font: …)` rule. The four
Neohellenic TTFs and their OFL licence sit in `backend/app/typst/fonts/`. Every
compile goes through `typstprint.compile_pages`, which passes that directory as the
only font path and sets `ignore_system_fonts=True`, so no host font can leak in.

The data reaches each template as one JSON string in `sys.inputs`: `roster` for the
rosters, `results` for the standings. Two routers call the printouts:
`routers/export_api.py` for rosters (through `rosterprint.render`) and
`routers/board_api.py` for standings (through `board/printout.render`). Both have
the `Tournament` loaded, and with it the `owner` relationship to the owning
`Fencer`, whose `email` is nullable.

The web UI uses IBM Plex and is not involved.

The owner creates their events under one specific account. The repository is
public, so that address cannot be written into code, specs or tests.

## Goals / Non-Goals

**Goals:**
- GFS Neohellenic only on printouts of tournaments the owner's account owns.
  Crimson Pro on every other printout.
- No stored state: the rule holds for past tournaments at their next download.
- The owner's address stays out of the repository.
- The output keeps not depending on host fonts.

**Non-Goals:**
- A per-tournament switch, or any UI for the choice.
- A face for the web, the mails or the link-preview cards.
- Changing the layout, sizes or paging of any printout. The A4 standings already
  measure their fitted size in Typst, so they adapt to the face on their own.

## Decisions

### D1. The rule keys on the Tournament Owner's address, listed in a setting

`settings.house_font_owners: str`, read from `HEMA_SQUIRE_HOUSE_FONT_OWNERS`, holds a
comma-separated list of addresses, empty by default. A tournament is a house
tournament when `tournament.owner` exists, has an `email`, and that email,
stripped and lower-cased, is in the stripped, lower-cased set parsed from the
setting.

- *Why the owner and not the downloader:* the face marks whose event it is. A
  console team member printing the owner's roster has to get the same paper as the
  owner.
- *Why a setting and not `owner_email`:* the deployment Owner (`owner_email`) is
  an administrative identity. The owner runs events under a different account, and
  could later add a second one (a club account). Reusing `owner_email` would tie
  two unrelated meanings together.
- *Why a list:* it costs nothing over a single address, and a second account needs
  no code change.
- *Alternatives rejected:* a stored column on `Tournament` set by the deployment
  Owner. That means a migration, an export version bump (v27), a UI control, and
  remembering to tick every new event, all to answer a question the owner field
  already answers. Hard-coding the address is ruled out by the public repository.

### D2. The face travels in the template's existing JSON input

`typstprint` defines `PrintFace = Literal["GFS Neohellenic", "Crimson Pro"]` and
`face_for(tournament: Tournament) -> PrintFace`. `rosterprint.render` and
`board.printout.render` take a required `face: PrintFace` and put it in their JSON
as `"font"`. Each template sets `text(font: input.font, …)` where it now names
Neohellenic. The two routers pass `typstprint.face_for(tournament)`.

- *Why in the JSON and not a separate `sys.inputs` key:* every template already
  decodes exactly one JSON value, and its header comment documents that value's
  fields. One more field keeps one source of input.
- *Why required, not defaulted:* a forgotten caller fails the type check instead of
  silently printing the wrong face.
- *Why a `Literal`:* the template receives only a family Squire carries. A typo
  would otherwise make Typst fall back to its embedded Libertinus with only a
  warning.

### D3. Crimson Pro ships as four static TTFs

The fonts directory gets `CrimsonPro-Regular.ttf`, `-Bold.ttf`, `-Italic.ttf` and
`-BoldItalic.ttf` from the upstream project (Fonthausen/CrimsonPro, `fonts/ttf`),
and its licence as `CrimsonPro-OFL.txt`. The existing `OFL.txt`, which covers
Neohellenic, is renamed `GFSNeohellenic-OFL.txt` so each licence names its face.

- *Why static rather than the Google Fonts variable file:* the templates select
  weight 700 and italic. Static instances map one-to-one to what Typst asks for,
  and match how Neohellenic is carried.

### D4. Tests check the face, not the pixels

- `face_for`: a tournament owned by a listed address, one with different letter
  case and whitespace, an unlisted owner, no owner, an owner with no address, and
  an empty setting. Real `Tournament()` and `Fencer()` objects, with the setting
  patched.
- Rendering: the binding's `Fonts` over the fonts directory reports both families
  with their four styles each. Every template compiled through
  `typst.compile_with_warnings` with each face produces no "unknown font family"
  warning, and so cannot have fallen back.

## Risks / Trade-offs

- [The setting is forgotten on deploy, so the owner's events print in Crimson Pro]
  → The deploy task adds it to the production `.env`, and `.env.example` documents
  it. The failure is visible on the first download and costs nothing to fix.
- [Crimson Pro sets wider or narrower than Neohellenic, so rosters wrap
  differently] → The rosters already wrap within rows, and the A4 standings refit
  their size by measuring in Typst. One look at a long roster and a full A4
  standings page in Crimson Pro is part of verification.
- [The owner transfers a tournament or changes their account address, and its
  face changes silently] → This is intended: the face follows ownership. An
  address change needs the setting updated, which the setting's comment says.
- [Crimson Pro lacks a glyph that Neohellenic had (Greek, rare Latin diacritics)]
  → Crimson Pro covers Latin Extended, including all Czech, Slovak, Polish and
  German letters. Neohellenic's Greek is only needed on house tournaments, which
  keep it.

## Migration Plan

No data migration. Deploy the code with
`HEMA_SQUIRE_HOUSE_FONT_OWNERS=<owner's event account address>` added to the
production `.env`, inside a deploy window (`deploy/upcoming-openings.sh`). To roll
back, revert the commit. Without the setting, everything prints in Crimson Pro,
which is harmless.

## Open Questions

(none)
