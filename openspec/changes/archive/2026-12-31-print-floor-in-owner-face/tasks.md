## 1. The face

- [x] 1.1 Export `face_for` and `PrintFace` from `adapters/office.py` (design D1); verify `tests/floor/test_floor_boundary.py` passes
- [x] 1.2 Give every print function in `sheets.py` the required `face`, read it as `sys.inputs.face` in `pool_sheet.typ`, `table.typ` and `elimination_*.typ`, and pass it from the five print endpoints in `pools_api.py` (design D2, D3); if `print-pool-ranking` has landed, do the same for its print; verify by a test over both faces that no print raises Typst's "unknown font family" warning
- [x] 1.3 Set `number-width: "tabular"` beside the font in the same templates (design D5); verify by a test that measures the ten digits in both faces, regular and bold, with that setting, and by one that no template sets the font without it
- [x] 1.4 Verify by API tests that a listed owner's tournament hands GFS Neohellenic and another's Crimson Pro to each of the five prints, and that a team member's download follows the owner
- [x] 1.5 Run the page tests in `test_floor_sheets.py` over both faces; verify the counts are the same in each

## 2. The bracket's heading

- [x] 2.1 Set the heading of the four `elimination_*.typ` with `fit` and copy `layout.typ` beside the filled template (design D4); verify by tests over both faces, with a long tournament name and a team's point targets, that 8, 16 and 32 give one page and 64 two

## 3. Finish

- [x] 3.1 Say in the comments of `app/config.py` and `deploy/.env.example` that the setting covers the floor's prints too; verify by reading that neither names an address
- [x] 3.2 Print each of the five from the running app in both faces; verify by eye that nothing is cut or overlaps that did not before
- [x] 3.3 Run `uv run ruff check .`, `uv run basedpyright`, `pytest tests/floor` and `pytest tests/test_print_face.py` from `backend/`; verify all pass
