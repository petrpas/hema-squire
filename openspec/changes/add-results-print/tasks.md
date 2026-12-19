## 1. Typst compile helper

- [x] 1.1 Move the Typst call (fonts dir, `ignore_system_fonts`, 200 ppi PNG) from `app/rosterprint.py` into `app/typstprint.py` as `compile_pages(template, fmt, inputs) -> list[bytes]`; `rosterprint.render` keeps its signature and takes the first page
- [x] 1.2 Run `pytest tests/test_roster_print.py -q` and confirm rosters print unchanged

## 2. Results template and renderer

- [x] 2.1 Write `app/typst/templates/results.typ` (design D3): three-part bold heading in a `(1fr, auto, 1fr)` grid, four-column table with only a rule under the header, one page per part with heading and header on each, A4 on `paper: "a4"`, 48em wide with `height: auto` on `paper: "long"`
- [x] 2.2 Write `app/board/printout.py`: `PDF_ROWS_PER_PAGE = 35`, `PNG_MAX_ROWS = 50`, the pure `split(rows, fmt)` (PDF: parts of 35; PNG: `ceil(n/50)` parts of `n // k`, the first `n % k` one longer), and `render(left, centre, right, headers, rows, fmt) -> list[bytes]` over `typstprint.compile_pages`
- [x] 2.3 Write the row builder (design D4): place, displayed name, `country_code` or nationality as written, club

## 3. Endpoint and strings

- [x] 3.1 Add catalogue keys `board.print.results`, `.no`, `.fencer`, `.nat`, `.club` in Czech and English
- [x] 3.2 Add `POST /api/tournaments/{slug}/board/{discipline}/results.pdf` and `.../results.png` with body `{english}` to `routers/board_api.py`: `_board_access`, 404 on an unknown discipline, 409 `nothing_placed` with no placed row, locale as `export_roster` decides; the PDF as a file named `<slug>-<discipline>-results.pdf`, the PNG as JSON `{files: [{filename, data}]}` named `-results.png` alone or `-results-1.png`… when split (design D5, D7)

## 4. Backend tests

- [x] 4.1 The PDF answers its signature, media type and name; the PNG answers a list of files, each decoding to a PNG, named `-results.png` alone and `-results-1.png`, `-results-2.png` when split
- [x] 4.2 `split` on PNG: 50 → [50], 51 → [26, 25], 71 → [36, 35], 100 → [50, 50], 101 → [34, 34, 33]; on PDF: 37 → [35, 2], 70 → [35, 35]
- [x] 4.3 An unpublished discipline with placed rows prints; one with none placed is refused 409 `nothing_placed`; a fencer outside the team is refused as Board refuses
- [x] 4.4 Rows are the placed rows only, numbered by place with shared places (1, 2, 3, 3, 5), and carry a person correction (check the rows passed to the renderer, not the PDF bytes)
- [x] 4.5 A team row is place, name and members' names only; a team without members is its line alone
- [x] 4.6 The PDF of 70 placed rows has 2 pages and of 37 rows has 2 pages; the PNG of 50 rows is one image and of 71 rows two images, the second opening at place 37
- [x] 4.7 A club containing Typst syntax renders at its usual width
- [x] 4.8 The PDF is set in one size, the largest at which every page holds its rows (design, Risks): full pages are filled past 12pt, wrapped clubs set it smaller, no page spills
- [x] 4.9 `uv run ruff check .` and `uv run basedpyright` pass

## 5. Frontend card

- [x] 5.1 Export `requestBlob` from `api.ts`; add `boardApi.resultsPdf(slug, discipline, english)` (Blob) and `boardApi.resultsPng(slug, discipline, english)` (the files list)
- [x] 5.2 Write `frontend/src/board/ResultsPrintCard.tsx` (design D6, D7): rail card titled for the discipline, English tick where `offersEnglishTick` holds, PDF and PNG icons in `HintedAction`, disabled while typesetting and when nothing is placed, refusal line; PNG decodes each file to an `image/png` Blob and saves them in order via `saveBlob`, and states the count when more than one
- [x] 5.3 Place the card in `StandingTab`'s panel between `PublishCard` and `AddFencerCard`
- [x] 5.4 Add the card's strings (title, hints for PDF and PNG, English tick) to `cs.json` and `en.json` in sentence case
- [x] 5.5 Test the card: both actions offered with placed rows, disabled with none, the tick hidden for an English-speaking organizer, a two-file PNG answer saved twice in order with the count stated
- [x] 5.6 `npm run typecheck`, `npm run check` and `npm test` pass from `frontend/`

## 6. The top four in bold

- [x] 6.1 Template bolds No. and Fencer where the place is at most `TOP_PLACES` (4), passed as `top_place`
- [x] 6.2 Public `ResultsTab` draws place and name strong for places 1 to 4, team rows' place too; test `src/results/resultsTop.test.tsx`
- [x] 6.3 Delta spec `board-publication` and the results-print look requirement state the rule

- [x] 6.4 "Stáhnout výsledky" → "Zrušit publikaci" ("Unpublish"), `btn-danger` in `PublishCard`; delta on the publish requirement

- [x] 6.5 Team template `team_results.typ` (owner's review): shared page in `results_page.typ`, no columns or header row, members beneath in smaller type; `team_row`; 16 teams per PDF page, 20 per image; heading capped at 19pt
- [x] 6.6 Tests: `team_row`, team split counts, a 17-team PDF on two pages, Typst syntax in a team name, a team discipline through the endpoint

- [x] 6.7 Team PNG as wide as its content (26em–48em) via `png-width` in `results-document`; long names wrap within their third, stated in the spec

- [x] 6.8 Team template: every team's name bold; places and members not

## 7. Check by eye

- [ ] 7.1 Print a real Board standing to PDF and PNG and compare with the NaDuel! 26 reference: heading, columns, the single rule, 35 rows per page; with over 50 placed, confirm Chrome downloads every image from one click
- [ ] 7.2 Open Pořadí on a narrow screen and confirm the card is in the panel's drawer
