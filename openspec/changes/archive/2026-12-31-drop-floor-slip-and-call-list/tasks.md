## 1. Backend

- [x] 1.1 Remove the slip from `progress.py`, `poolbouts.py`, `api.py`, `public.py` and `schemas.py` (design D1), with its test; verify that `pytest tests/floor` passes and `grep -rn slip app/floor` finds nothing
- [x] 1.2 Remove the call list from `poolbouts.py`, `pools_api.py` and `pools.py` (design D2), with its test; verify that `pytest tests/floor` passes and that re-planning still freezes a pool with a recorded bout

## 2. Frontend

- [x] 2.1 Remove the column from `TodayTab`, the line from `PublicProgram` and the section from `RunningActions`, with their types and texts in both locales; verify by the component tests, the locale parity test, and no `slip`, `behind`, `ahead` or `callList` left under `floor` in the locales

## 3. Finish

- [x] 3.1 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor`; from `frontend/`, `npm run typecheck`, `npm run check` and the floor tests; verify all pass
