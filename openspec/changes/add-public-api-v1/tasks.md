## 1. Skeleton

- [x] 1.1 Create `app/api_v1/` with a FastAPI sub-application mounted at `/api/v1` in `main.py`, its own OpenAPI at `/api/v1/openapi.json` and docs at `/api/v1/docs` (D1)
- [x] 1.2 Loopback credential `hsq_loop_` (HMAC with a per-process key, 60 s, fencer and token id) accepted by `_presented_fencer`, setting `request.state.via_token`; a shared `httpx.AsyncClient` over `ASGITransport` (D2)
- [x] 1.3 Adapter helper: resolve `api_principal`, check the tournament permission, close the DB session, call the console route, translate the answer (D2, D3)
- [x] 1.4 Error translation to `{"errors": [{code, params, field, hint}]}` with a hint catalogue (D4)

## 2. Registry and checks

- [x] 2.1 `app/api_v1/registry.py`: every console `(method, path)` as `Offered(op)` or `Withheld(reason)`, each v1 operation with its `(area, level)` read by `api_principal` (D7)
- [x] 2.2 Test: every console route recorded, no record without a route
- [x] 2.3 Description lint: every v1 model field and enum value has a non-empty description
- [x] 2.4 Snapshot `tests/api_v1/openapi.snapshot.json`, the equality test, and the regeneration script that refuses to write a breaking change (D6)
- [x] 2.5 Compatibility checker with a test per break kind: removed operation, removed property, newly required input, narrowed type, removed input enum value; added optional field passes
- [x] 2.6 Test: every code reachable through a v1 operation has a hint

## 3. Setup operations

- [x] 3.1 v1 models with descriptions for tournament, features, mode, discipline, exclusions, extra item, discount code, taxonomy, suggestions (D3)
- [x] 3.2 Adapters: tournaments list and create, tournament read (with `setup_missing`) and patch (`exclude_unset`), features, mode, exclusions (D8)
- [x] 3.3 Adapters: disciplines, extra items, discount codes, taxonomy, suggestions

## 4. Data operations

- [x] 4.1 v1 models with descriptions for the fencer list, export tables, summary, revenue, operations, import state, dedup groups and decisions, rules, payments reads
- [x] 4.2 Adapters: fencer list, export tables/table/summary/revenue/json, roster PDF/PNG as files (D5)
- [x] 4.3 Adapters: import upload (multipart), status, match, dedup, dedup groups, dedup decide, issue preview and issue, operations list and one operation (D5)
- [x] 4.4 Adapters: rules CRUD and journal, payment reads, discount code redemptions

## 5. Tests

- [x] 5.1 One test per adapter against the real console route: same effect, normalised state answered, refusal codes wrapped
- [x] 5.2 Token permission: read token refused on a write with `token_permission_missing`; account without console access refused; owner owing terms refused
- [x] 5.3 An import driven end to end through v1 gives the same fencer list as the console path
- [x] 5.4 PATCH with an omitted field leaves it unchanged
- [x] 5.5 Withheld routes: publish, cancel, delete, team and fio-token refuse a token and are absent from the v1 document
- [x] 5.6 A v1 write does not deadlock SQLite through the loopback
- [x] 5.7 Extend `test_api_contract.py` (schemathesis) to the v1 document

## 6. Checks

- [x] 6.1 `uv run ruff check .`, `uv run basedpyright`, `uv run deptry .` from `backend/`
- [x] 6.2 By hand: create a draft, set it up and download a roster with `curl` and a token against a local server; read `/api/v1/docs`
