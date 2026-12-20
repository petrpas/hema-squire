## Context

The console API is 177 routes under `/api`, organised per screen (`tournaments`,
`registrations`, `payments`, `import_api`, `rules_api`, `export_api`, …). Logic
lives partly in the routers (`update_tournament` carries the VS-series and
language rules inline). Refusals are a mix of the envelope from `app/errors.py`
(`{"detail": {"errors": [{field, code, params}]}}`) and bare
`HTTPException(detail="code")`. `schemas.py` carries no `description=`. The
OpenAPI document is generated and fuzzed by `tests/test_api_contract.py`
(schemathesis), and `tests/test_constraints_mirror.py` already guards a mirror of
it.

The owner chose (2026-12-20) variant **C**: v1 as adapters calling the console API
in-process, with an OpenAPI snapshot guarding the contract, over freezing the
console routes (A) or extracting a shared domain layer first (B). Tokens come from
`add-api-tokens`.

## Goals / Non-Goals

**Goals:**
- A contract scripts and agents can rely on, checked by CI rather than by care.
- No second implementation of any rule: the console route stays the only one.
- Console routes keep changing freely. The adapter absorbs the difference.

**Non-Goals:**
- Refactoring router logic into a domain layer (variant B). Adapters can be
  dissolved into it later, one at a time.
- Withheld operations (proposal). Each can be added later as an additive change.
- Explanations of consequences (`add-setup-explanations`, later).

## Decisions

### D1. A sub-application at `/api/v1`
`app/api_v1/__init__.py` builds a `FastAPI` sub-application mounted at `/api/v1`.
It has its own OpenAPI document, docs and exception handlers, and the parent's
middleware (including the token activity record) wraps it. A sub-app instead of
routers in the parent keeps the v1 OpenAPI document free of console routes,
without filtering, and makes the snapshot exactly the contract.

### D2. Adapters, loopback, and the loopback credential
An adapter is an `async def` route that:
1. resolves the caller through `api_principal(area, level)` (`add-api-tokens`) and
   checks the tournament permission;
2. **closes its DB session** before step 3, because SQLite allows one writer and
   the console route opens its own;
3. calls the console route through a shared
   `httpx.AsyncClient(transport=ASGITransport(app=root_app), base_url="http://loopback")`
   with a loopback credential;
4. translates the answer (D4, D5).

Console routes refuse tokens (`add-api-tokens` D3), so the loopback cannot forward
the caller's token. It carries a **loopback credential**: `hsq_loop_` + an HMAC
over `(fencer_id, token_id | 0, expiry 60 s)` keyed by a per-process random key,
generated at start-up and never stored or sent anywhere. `_presented_fencer`
accepts it and sets `request.state.via_token`, so journals and the activity record
attribute the work. A credential minted in one worker is meaningless in another or
outside the process. That is intended, because the loopback never leaves the
process.

*Alternatives:* calling route functions directly loses dependency resolution and
validation. Minting a short session JWT would be valid across processes and, if
leaked, everywhere.

### D3. v1 models are their own declarations
`app/api_v1/models.py` declares every v1 input and output model, initially
field-for-field copies of the console models they front, with `description=` on
every field and every enum value. They are copies, not imports, because importing
would make a console rename a silent v1 break. The snapshot (D6) would catch it,
but at the wrong moment. The adapter maps explicitly: request `model_dump(exclude_unset=True)`
(so a PATCH that omits a field leaves it untouched, as the console's
`update_tournament` expects) and response `V1Out.model_validate(console_json)`
with explicit renames where shapes diverge.

### D4. One refusal envelope
`app/api_v1/errors.py` translates any loopback 4xx: bare `detail: "code"` and the
console envelope both become `{"errors": [{"code", "params", "field", "hint"}]}`.
Hints come from a v1 catalogue keyed by code (English, one line). A code without a
hint fails a test that collects every code the console can raise in a v1-fronted
route (grep of `HTTPException(..., detail=...)` plus the `_TYPE_CODE_MAP`).
Validation errors on v1's own models use the same envelope.

### D5. Long-running work and files
Import upload, matching and deduplication answer `202 {"operation_id"}` as the
console does. v1 adds `GET /api/v1/tournaments/{slug}/operations/{id}` over the
console's operations listing. Uploads are forwarded as multipart. Downloads (roster
PDF/PNG, JSON export) are forwarded with content type and disposition.
`ASGITransport` buffers the body, which is acceptable at these sizes.

### D6. The contract check
`backend/tests/api_v1/openapi.snapshot.json` is committed and is the contract.
- A test renders the v1 document and fails on any difference from the snapshot,
  so every contract change shows up as a diff in review.
- The snapshot is updated only by `uv run python ../scripts/api_v1_snapshot.py` (from `backend/`),
  which first runs a compatibility check from the committed snapshot to the new
  document and refuses to write on a break. A break is a removed path or
  operation, a removed input or output property, a property newly required on
  input, a narrowed type, or an input enum value removed. The script names the
  break and the way out (a v2).
- A hand edit of the snapshot is possible, but it shows as a diff of the contract
  file itself, where review looks anyway. Comparing against `origin/main` in CI
  was rejected: on a push straight to main, which this repository does, the
  baseline is the commit being tested.

A small Python checker over the two JSON documents rather than `oasdiff` (Go):
one fewer toolchain, and the rule set is short.

### D7. The registry
`app/api_v1/registry.py` maps every console `(method, path)` to
`Offered("<v1 operation id>")` or `Withheld("<reason>")`. A test iterates the
parent `app.routes` (skipping the `/api/v1` mount, static and preview routes) and
fails on an unrecorded route or a record without a route. The same file carries
each v1 operation's `(area, level)`, which `api_principal` reads, so the
permission and the classification cannot disagree.

### D8. Surface mapping
Setup: `GET/POST /tournaments`, `GET/PATCH /tournaments/{slug}` (console
`TournamentOut` with `setup_missing`), `GET/PATCH …/features`, `PATCH …/mode`
(console `registrations-kept-by`), `PUT …/discipline-exclusions`,
`POST/PATCH/DELETE …/disciplines[/{discipline}]`, `POST/PATCH/DELETE
…/extra-items[/{id}]`, `GET/POST/PUT/DELETE …/discount-codes[/{id}]`,
`GET /taxonomy/disciplines`, `GET /suggestions`.
Data: `GET …/fencers` (console `/sheet`), `GET …/export/tables|table|summary|revenue|json`,
`POST …/export/roster.{pdf|png}`, `POST …/import`, `GET …/import/status`,
`POST …/import/match`, `POST …/import/dedup`, `GET …/import/dedup/groups`,
`POST …/import/dedup/decide`, `GET/POST …/import/issue`, `GET/POST/PATCH/DELETE
…/rules[/{id}]`, `GET …/rules/journal`, `GET …/operations[/{id}]`,
`GET …/payments/transactions|credited|uncredited|order-lines`,
`GET …/discount-codes/redemptions`.
The v1 names are chosen for a reader of the API (`fencers`, `mode`), not copied
from the console where the console name is a screen's word.

### D9. Rate limits
Only the per-token limit from `add-api-tokens` applies, counted once per v1 call.
Loopback calls carry the loopback credential and are not counted. The IP-keyed
password throttle never sees them, since v1 fronts no password route.

## Risks / Trade-offs

- [An adapter falls behind a console change] → Adapter tests per operation run
  against the real console route, so a console rename breaks the adapter's test,
  not a client in production. The snapshot makes the v1 side explicit.
- [SQLite lock contention through the loopback] → The adapter closes its session
  before calling (D2). There is a test that a v1 write inside a v1 request does
  not deadlock.
- [Twice the request overhead] → In-process. The volumes are tiny next to console
  traffic.
- [Copying ~40 models and writing descriptions is the bulk of the work] → It is
  also the value: descriptions are the semantics an agent and a script author
  read. They are written by someone who knows the mechanism, per field, and not
  generated.
- [Error codes as contract freeze console naming] → Only codes reachable through
  v1, and only their v1 spelling: the catalogue can rename on translation if the
  console renames.

## Migration Plan

Additive. Deploy after `add-api-tokens`. Respect `deploy/upcoming-openings.sh`.
Rollback is a revert, since no data changes.

## Open Questions

None. The owner confirmed all four defaults on 2026-12-20:
1. Payment writes, clearing an import and Sheets export are withheld in v1.
2. A v1 version is kept six months after its successor.
3. The docs and OpenAPI are public without an account.
4. Hints are English only.
