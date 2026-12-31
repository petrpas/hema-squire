## 1. The pages

- [x] 1.1 Divide the matches into pages in a pure function (design D1, D2); verify by tests for every size from 2 to 128 that each match stands on exactly one page and that the third place is on the last one
- [x] 1.2 Write `bracket.typ` with its function in `sheets.py` (design D2, D3, D4, D5, D6); verify by tests in both faces, with long names, that 2, 4, 8 and 16 give one page, 32 three, 64 five and 128 nine, that a name with Typst syntax stays text, and by reading the rendered page's text positions that no name leaves the page
- [x] 1.3 Print through it, with the headings in English, and remove the old templates and `NoTemplate` (design D2, D7); verify by API tests that winners and scores recorded so far reach the pages for 16 and for 64, that a result without a score prints its winner, and that the seeding test passes with its lists kept as literals
- [x] 1.4 Rework the look after the owner's comments (design D4, D5): no number, piste or score box, seeds at the left end, one baseline, centred round names, byes not drawn; verify by tests that a bye is left out and its fencer has the seed in the second column

## 2. Finish

- [ ] 2.1 Print from the running app a bracket of 4 teams, one of 16 with the third place, one of 32 with byes and one of 128, some empty and some half recorded; verify by eye on paper that a score can be written at the end of its line and that a piece cut out still says what it is
- [x] 2.2 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor`; verify all pass
