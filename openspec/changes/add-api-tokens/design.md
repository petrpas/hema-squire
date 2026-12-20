## Context

`app/auth.py` knows one credential: an HS256 session JWT (`create_token`) with
`token_ttl_hours`, invalidated in bulk by `Fencer.sessions_valid_from`. Every route
resolves its caller through `current_fencer` or `optional_fencer`, both of which go
through `_presented_fencer`. Console authorization is `require_console_access`
(owner or team member, the owner also held to the organizer data terms). Throttling
exists only for password endpoints (`app/ratelimit.py`, slowapi keyed by client
address). Nothing records who changed a tournament's setup.

The audience (exploration of `openspec/mcp_interface.md`, 2026-12-20) is
experienced Claude Code users who want to set up tournaments, import and export
without the GUI, or script Squire. The owner decided: one token per need with
checkboxes (setup / fencer data × read / read & write), covering all the account's
tournaments for now and per-tournament later; payments count as fencer data;
mandatory expiry of at most one year.

## Goals / Non-Goals

**Goals:**
- A long-lived, individually revocable credential that can never do more than its
  account and, by construction, never reach account-level operations.
- A grant shape that admits per-tournament grants later without a migration.
- Enough visibility that an organizer can see what a token did.

**Non-Goals:**
- Any route that admits a token. That is `add-public-api-v1`.
- OAuth, client registration, consent screens.
- Per-tournament grants in the UI.
- Showing token activity to the rest of a tournament's team.

## Decisions

### D1. Token format and storage
`hsq_pat_` + `secrets.token_urlsafe(32)`. Stored as the SHA-256 hex digest (unique
index), never the token. scrypt is unnecessary: the secret has 256 bits of entropy,
so a fast hash cannot be brute-forced, and a fast hash keeps per-request lookup
cheap. The last four characters are kept as `hint`. The prefix lets
`_presented_fencer` dispatch without trying to decode a JWT, and lets secret
scanners (gitleaks, GitHub) recognise a leaked token. Add a gitleaks rule for
`hsq_pat_[A-Za-z0-9_-]{43}`.

### D2. Model
```
ApiToken        id, fencer_id → fencers (cascade), name, token_hash (unique), hint,
                created_at, expires_at NOT NULL, revoked_at NULL, last_used_at NULL
ApiTokenGrant   id, token_id → api_tokens (cascade), tournament_id NULL → tournaments
                (cascade), area {setup, data}, level {read, write}
                unique (token_id, tournament_id, area)
ApiTokenActivity id, token_id → api_tokens (cascade), tournament_id NULL (set null),
                method, path, status, at
```
A `NULL` tournament means "every tournament the account can open". This change
writes only `NULL` grants. A grant row instead of two columns on the token is what
lets per-tournament grants arrive as data, not as a migration. An area left *off*
has no row. Tokens belong to accounts, so they are not part of the tournament
export.

### D3. Admission is opt-in per route (allow-list)
`_presented_fencer` recognises the `hsq_pat_` prefix and, unless the request is
being resolved for a route that declared token admission, refuses with
`401 token_not_accepted`. `current_fencer` and `optional_fencer` therefore refuse
tokens everywhere, with no change to the 177 existing routes.

The opt-in is a separate dependency factory, `api_principal(area, level)`, which
returns an `ApiPrincipal(fencer, token | None)`. For a session it behaves like
`current_fencer`. For a token it validates the token (D5) and carries the required
area and level for the per-tournament check (D4).

*Alternative considered:* a deny-list of account routes (password, address,
deletion, team). Rejected because every route added later would be open to tokens
by default, and that drift goes in the dangerous direction.

### D4. Authorization is the meet of grant and console access
`require_token_permission(session, principal, tournament, area, level)` calls the
existing `require_console_access(session, tournament, fencer)` first, so the
terms, team membership and ownership checks stay single-sourced. For a token it
then requires a grant with `tournament_id IS NULL OR = tournament.id`, the same
area, and level ≥ required (`write` ⊇ `read`). It refuses with
`403 token_permission_missing`, detail `{area, level}`. Tournament creation
requires a `NULL` setup/write grant plus `require_role(ORGANIZER)`.

### D5. Ending a token
Valid iff not revoked, `now < expires_at`, the account is not deleted, and
`created_at ≥ fencer.sessions_valid_from` (when set). Reusing the watermark means a
password change, a reset and an address change end tokens with no change to
those flows, consistent with "a token never outlives the sessions of the moment it
was made". The API tab derives the reason in that order: revoked, expired, ended
by a sign-out of all sessions. Account deletion execution deletes the rows
(cascade). A pending deletion does not end tokens, matching sessions.

### D6. Creation asks for the password and mails a notice
Turning a stolen browser session (hours) into a one-year credential is the
escalation to block. The create endpoint verifies the current password and goes
under the existing password-endpoint throttle, since it verifies with scrypt. It
then queues a notice through the outbox (`outgoing-mail`), in the account's
language. Validity is posted as a number of days within {30, 90, 365}. The server
refuses anything above 365 (`token_validity_too_long`) regardless of the client.

### D7. Rate limit and last use
A second slowapi `Limiter` keyed by token id (`api:<id>`), 120/minute, applied by
the `api_principal` dependency rather than by decorators, so every admitting route
gets it without remembering to. The in-process loopback of `add-public-api-v1`
carries its own credential and is not counted. `last_used_at` is written at most
once a minute per token, so SQLite does not take a write lock on every read.

### D8. Activity record
`api_principal` marks the request (`request.state.api_token`, with the tournament
id once resolved). A small HTTP middleware, after the response, inserts an
`ApiTokenActivity` row for a marked request whose method is not GET or HEAD, with
the route's path template and the status. A dependency cannot see the status, and
the middleware alone does not know which credential was accepted, so it takes both
pieces. Reads are not recorded, which keeps the table small and the record about
what changed. The path template (`/api/v1/tournaments/{slug}/…`) is stored rather
than the raw path: the tournament is kept through `tournament_id`, and no query
values are kept.

The template is read from `request.scope["route"].path`, which carries the
router's prefix on FastAPI 0.139's lazily included routers. The middleware is
pure ASGI and writes the line in a session of its own after the response;
`tests/conftest.py` points that session at the test engine as it does for
`operations`. The API tab lists the newest 100 lines of a token and the count
of the rest.

### D9. Retention
The existing retention pass (`retention.py`) deletes activity older than 90 days
and tokens whose `revoked_at` or `expires_at` is more than 90 days past, together
with their grants and activity.

### D10. Organizer terms version
Bump `ORGANIZER_TERMS_VERSION`, add the token-export paragraph to the terms text in
every bundled locale. Existing owners are asked again on their next console visit,
which is the existing mechanism. A token request by an owner who owes the terms is
refused by `require_console_access` like any other. Acceptance stays in the
browser.

### D11. UI
A third Profile tab, `API`, shown to accounts with the organizer role, a team seat
or an existing token (`ProfileTabs.tsx`, route via `profile()` in `routes.ts`).
Sections: the list (one row per token, unfolding into its activity) and
`Nový token…` (`Modal`: name, validity select, two three-way controls, password).
After success the dialog swaps to the one-time display with a copy control. The
token lives only in that component's state and is dropped on close. Revoke is a
confirm `Modal`. Day skin and night skin both apply. Copy is sentence case, and
levels read `Vypnuto` / `Číst` / `Číst a zapisovat`.

## Risks / Trade-offs

- [A token in a dotfile leaks] → It is limited to configuration and fencer data,
  expires within a year, is recognisable by prefix to secret scanners, and its
  writes are visible on the Profile page.
- [A token holding fencer data at *read* puts personal data into an LLM] → This
  is the organizer's export by the new terms (D10). The organizer chooses the
  level per token.
- [The watermark ends tokens on an address change, which an organizer may not
  expect] → The API tab states why each token ended. The alternative, tokens
  surviving an account recovery, is worse.
- [SQLite write pressure from `last_used_at` and activity] → last use throttled to
  once a minute, reads not recorded.
- [No route admits a token yet, so this change is dark on its own] → It is the
  first of three proposed together. The tab can ship hidden behind the existing
  "parked" note until `add-public-api-v1` lands.

## Migration Plan

One Alembic migration adding three tables, no data migration. The terms bump
takes effect on deploy, so owners re-accept on their next console visit. Respect
`deploy/upcoming-openings.sh`, since the re-acceptance dialog should not greet an
organizer in the hour before their registration opens. Rollback: revert, and the
tables are inert.

## Open Questions

None. The owner confirmed every default on 2026-12-20:
1. Rate limit 120 requests a minute per token.
2. Activity and ended tokens kept 90 days.
3. Creation asks for the password and mails a notice.
4. The API tab is visible to organizers, team members and anyone holding a token.
5. Validity choices 30 / 90 / 365 days, 90 preselected.
6. The tab is not parked. The change is committed to main but deployed together
   with `add-public-api-v1`, so owners are not asked to re-accept the terms for a
   feature that admits nothing yet.
