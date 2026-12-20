## 1. Model and migration

- [x] 1.1 Add `ApiToken`, `ApiTokenGrant` (area `setup|data`, level `read|write`, nullable `tournament_id`) and `ApiTokenActivity` to `app/models.py`, with cascades as design D2 states
- [x] 1.2 Alembic migration for the three tables; unique index on `token_hash` and on `(token_id, tournament_id, area)`
- [x] 1.3 Add a gitleaks rule for `hsq_pat_[A-Za-z0-9_-]{43}` beside the password-hash rule

## 2. Authentication

- [x] 2.1 In `app/auth.py`: generate (`hsq_pat_` + `token_urlsafe(32)`), hash (SHA-256) and validate a token: revoked, expired (`token_expired`), deleted account, created before `sessions_valid_from` (D1, D5)
- [x] 2.2 `_presented_fencer` refuses a `hsq_pat_` credential with `401 token_not_accepted`, so `current_fencer` and `optional_fencer` refuse tokens on every existing route (D3)
- [x] 2.3 Add `api_principal(area, level)` returning `ApiPrincipal(fencer, token | None)`, accepting a session or a token, and `require_token_permission(...)` that calls `require_console_access` first and then checks the grant (`403 token_permission_missing` with `{area, level}`) (D3, D4)
- [x] 2.4 Tournament creation through a token requires a `NULL` setup/write grant and the organizer role (D4)
- [x] 2.5 Per-token limiter (120/min, `429 rate_limited`) applied inside `api_principal`; `last_used_at` written at most once a minute (D7)
- [x] 2.6 Activity recording for token writes: `api_principal` marks the request, and a middleware records the path template and status after the response (D8)

## 3. Token management endpoints

- [x] 3.1 `GET /api/account/tokens` (list with grants, state, reason ended, activity), `POST /api/account/tokens` (name, `validity_days` ∈ {30, 90, 365}, levels, password; under the password throttle; refuses `token_validity_too_long`, `wrong_password`, `token_without_permission`), `POST /api/account/tokens/{id}/revoke`. None of them admits a token (D6)
- [x] 3.2 Token-created notice mail through the outbox in the account's language, with templates in every bundled locale (D6)
- [x] 3.3 Retention pass deletes activity older than 90 days and tokens ended more than 90 days ago (D9)

## 4. Organizer terms

- [x] 4.1 Bump `ORGANIZER_TERMS_VERSION` and add the token-export paragraph to the terms text in every bundled locale (D10)

## 5. Frontend

- [x] 5.1 Third Profile tab `API` with its own address via `routes.ts`, shown to accounts with the organizer role, a team seat or a token (D11)
- [x] 5.2 Token list: name, hint, permissions, created, expiry (date and days left), last use, ended state with reason, unfolding into activity
- [x] 5.3 `Nový token…` `Modal`: name, validity select, two three-way level controls, password; on success the one-time display with a copy control; the token is dropped on close
- [x] 5.4 Revoke confirmation `Modal`
- [x] 5.5 Locale strings in every bundled language; check both skins (the Profile page is always night, so night is the one that applies; checked in the browser)

## 6. Tests

- [x] 6.1 Every existing route refuses a valid token with `401 token_not_accepted` (iterate `app.routes`, call each with a token, expect 401 or the route's own 404/422 before auth)
- [x] 6.2 A test-only route declaring `api_principal("setup", "write")`: read-only grant refused, write grant admitted, no console access refused, owner owing terms refused
- [x] 6.3 Token ends on revoke, expiry, password change, reset, address change and executed deletion; a password change does not end a token made after it
- [x] 6.4 Creation refuses a wrong password, a validity of 400 days and both areas off; a successful creation returns the token once, stores only the digest and queues the notice
- [x] 6.5 Per-token rate limit is independent of the address; a write leaves an activity line and a read does not
- [x] 6.6 Retention deletes old activity and tokens ended 91 days ago, keeps a live token
- [x] 6.7 Frontend: the tab is absent for a plain fencer; creation shows the token once; revoke needs confirmation

## 7. Checks

- [x] 7.1 `uv run ruff check .` and `uv run basedpyright` from `backend/`
- [x] 7.2 `npm run typecheck` and `npm run check` from `frontend/`
- [x] 7.3 By hand: create a token in the browser, see the mail, revoke it, change the password and see a second token ended
