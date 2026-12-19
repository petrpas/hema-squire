## 1. Fonts

- [x] 1.1 Fetch Crimson Pro Regular, Bold, Italic and BoldItalic static TTFs and the OFL text from the upstream Fonthausen/CrimsonPro repository (`fonts/ttf`). Read the licence, then place them in `backend/app/typst/fonts/` with the licence saved as `CrimsonPro-OFL.txt` (design D3)
- [x] 1.2 Rename `backend/app/typst/fonts/OFL.txt` to `GFSNeohellenic-OFL.txt` so each licence names its face
- [x] 1.3 Confirm with the binding's `typst.Fonts` over the fonts directory that the families "GFS Neohellenic" and "Crimson Pro" each list four styles

## 2. The rule

- [x] 2.1 Add `house_font_owners: str = ""` to `Settings` in `backend/app/config.py`, with a comment: comma-separated account addresses whose tournaments print in GFS Neohellenic, kept out of the public repository, and to be updated when an address changes
- [x] 2.2 Document `HEMA_SQUIRE_HOUSE_FONT_OWNERS=` in `deploy/.env.example` beside `HEMA_SQUIRE_OWNER_EMAIL`
- [x] 2.3 In `backend/app/typstprint.py` add `PrintFace = Literal["GFS Neohellenic", "Crimson Pro"]` and `face_for(tournament) -> PrintFace`: the owner's email, stripped and lower-cased, against the parsed setting; no owner, no email or an empty setting gives Crimson Pro (design D1)

## 3. Templates and callers

- [x] 3.1 `discipline_roster.typ`, `team_roster.typ`, `results_page.typ`: replace the named font with `input.font` and add `font` to each header comment's input description
- [x] 3.2 `rosterprint.render` and `board/printout.render` take a required `face: PrintFace` and put it in their JSON as `"font"` (design D2)
- [x] 3.3 `routers/export_api.py` (roster download) and `routers/board_api.py` (`_printout`) pass `typstprint.face_for(tournament)`
- [x] 3.4 Update the module docstrings of `typstprint.py` and `rosterprint.py`, which say the printouts are set in the fonts shipped beside them, to name both faces and the rule

## 4. Tests

- [x] 4.1 `face_for` covers a listed owner, a listed owner in different case with whitespace, an unlisted owner, no owner, an owner with no address, and an empty setting, using real `Tournament()` and `Fencer()` objects
- [x] 4.2 Every template (discipline roster, team roster, individual results, team results) compiled with each face through `typst.compile_with_warnings` gives no "unknown font family" warning
- [x] 4.3 An endpoint test in each of `test_roster_print.py` and `test_results_print.py`: the same download for a house-owned and an other-owned tournament reaches the renderer with GFS Neohellenic and with Crimson Pro respectively
- [x] 4.4 Update existing calls of `rosterprint.render` and `printout.render` in the tests to pass a face. Run `pytest tests/test_roster_print.py tests/test_results_print.py -q --maxfail=3 --tb=short --show-capture=no`

## 5. Checks and verification

- [x] 5.1 From `backend/`: `uv run ruff check .` and `uv run basedpyright` pass
- [x] 5.2 Render by hand, in Crimson Pro, a 60-row discipline roster PNG, a 90-row roster PDF and a full A4 standings page. Check that rows wrap within their cells and the A4 page is filled to its foot; set the house face beside them for comparison
- [x] 5.3 Before the deploy: the owner adds `HEMA_SQUIRE_HOUSE_FONT_OWNERS` with their event account's address to the production `.env`. Deploy inside a window from `deploy/upcoming-openings.sh`, then download one roster from one of the owner's tournaments and one from another organizer's
- [x] 5.4 Team results (`team_results.typ`): a gap between a team's name and its members' line in either face. In Crimson Pro the name's descenders met the members' accented capitals (owner's review)
