## 1. CSV writer

- [x] 1.1 Add a writer (in `backend/app/board/`, e.g. `resultscsv.py`) that turns a tournament and its `ResultsOut` into the CSV bytes: the BOM, `;` as separator, the header row and the thirteen columns in the order the spec states (design D3–D6)
- [x] 1.2 Write `gender` and `material` as the taxonomy's words, `weapon` as stored, `nationality` as the alpha-2 country where one resolves, else as written (D4, D5)
- [x] 1.3 Neutralise text cells beginning with `=`, `+`, `-`, `@`, tab or CR with a leading `'`, never `place` or `hr_id` (D7)
- [x] 1.4 Build `results_link` from `settings.public_base_url` and the discipline's slug, quoted as `resultspreview.py` quotes it

## 2. Route

- [x] 2.1 Add `GET /api/tournaments/{slug}/results.csv` beside `GET /results` in `backend/app/routers/board_api.py`, under the same gate, built from `public_results` (D3)
- [x] 2.2 Answer `text/csv; charset=utf-8` with `Content-Disposition: attachment; filename="{slug}-results.csv"`; a readable tournament with nothing published answers the header row alone (D9, D10)

## 3. Tests

- [x] 3.1 In `backend/tests/test_board_api.py`: two published disciplines and one unpublished give the published rows only, in discipline order, each standing's rows in order, with shared places repeated
- [x] 3.2 A team discipline gives one row per team and none per member; unplaced rows are absent
- [x] 3.3 The file opens with the BOM, splits on `;`, and a fencer without HR ID or club has those cells empty; `weapon` reads `SA`/`SB` for sabre and sword & buckler
- [x] 3.4 A name beginning with `=` is written with a leading `'`
- [x] 3.5 Nothing published answers the header row alone; a draft tournament answers 404 to a visitor without a credential

## 4. Checks

- [x] 4.1 `uv run ruff check .` and `uv run basedpyright` pass from `backend/`
- [x] 4.2 Open the CSV of a local tournament in LibreOffice or Excel with Czech locale and confirm the columns split and diacritics read correctly
