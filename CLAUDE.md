# Squire UI — design prohibitions

Full design spec: `openspec/squire-design-spec.md` ("Bureau 1952"). This section
(copied from spec section 8) is binding for all Squire frontend work regardless
of what else is in context.

This list takes precedence over everything else. The implementation NEVER uses:

- gradients, shadows (`box-shadow`, `text-shadow`), blur, glow
- zebra stripes in tables
- `border-radius` > 2px, EXCEPT through the skin geometry tokens
  (`--radius-card`, `--radius-pill`, `--radius-plate`, `--radius-chip`), which
  are 2px in the day skin and larger only under `[data-skin="night"]`
- pure white `#FFF` or pure black `#000`
- default blue links or the browser's default blue focus outline
- emoji or filled icons
- skeleton shimmer, spinners, animated progress bars
- toasts with entrance animations; confirmations are static and leave via
  fade-out
- weight 600+, EXCEPT `--weight-display` on display headings, which is 500 in
  the day skin and 700 only under `[data-skin="night"]`
- Title Case, exclamation marks in system copy
- more than one saturated color (`--stamp` is the only one)
- any hex value outside `tokens.css`

One carve-out from the last two, by name: a national flag stating a nationality
on the public entrants roster or the public results, or naming a country in the
nationality picker the account form and the Profile page share, carries its
country's colors (specs `public-entrants`, `board-publication`,
`fencer-accounts`). It is exempt from nothing else, and a flag anywhere else is
a second saturated color.

A second carve-out, also by name: on the Discord results card (spec
`results-previews`), which Discord draws and not Squire, a flag stating a
nationality is Discord's unicode flag emoji — the one place a flag is an
emoji — and Russia is written `rus` instead, since an emoji cannot be
greyscale. The same card writes places 1 to 3 as the medal emoji 🥇 🥈 🥉, the
only other emoji it carries. Neither reaches any screen Squire draws itself.

A third carve-out, also by name: the draw's mark colors, `--mark-1` to
`--mark-6` in `tokens.css` (spec `design-system`, The draw's marks). They are
muted, each less saturated than `--stamp`, and are worn only as the frame
of a fencer's tile whose highlighted value is shared, in the floor's draw —
never as text or ground, and on no other screen. They do not count as a second saturated color.

Everything else on this list binds both skins. The night skin is defined in
`openspec/specs/design-system` (Requirement: Skins) and nowhere else.

# Frontend conventions

Components live one per file; a file approaching ~300 lines should be split
along component seams. Panels composed of sections keep the orchestrator thin
and give each section its own file under a directory named after the panel
(see `frontend/src/setup/`).

Navigation lives in the route table in `App.tsx`; no screen owns navigation
callbacks as props. A path is never spelled out twice — build it from the
functions in `routes.ts` (`home`, `detail`, `picker`, `consolePath`, `admin`,
`profile`) whether navigating with `<Link>` or `navigate()`.

## Running tests

Default invocation inside an agent loop:

    pytest <scope> -q --maxfail=3 --tb=short --show-capture=no

- Scope to what changed (`tests/test_payment_ledger.py`, `tests/test_registrations.py`,
  `tests/floor`). The full suite belongs to CI and the pre-push hook, not to a per-edit hook.
- `tests/test_api_contract.py` fuzzes every operation at about two seconds each. In the loop
  run only the operations the change touches, by a piece of their path:
  `pytest tests/test_api_contract.py -k "discount-codes"`. The whole file belongs to CI and
  the pre-push hook.
- A scope that takes over a minute runs with `-n 4 --dist worksteal`. Not for a file or two:
  each process imports the app again.
- Never pass `--cov` during the loop. Coverage reports are for CI.
- On failure: triage with `--tb=line`, then re-run the single failing test with `--tb=long`.
  Do not dump multiple full tracebacks at once.
- Hypothesis: use `--hypothesis-profile=dev` (max_examples=20). The `ci` profile runs the
  full budget.
- The OpenSpec spec is the source of truth for behavior; tests are its encoding. Read the
  spec before reading test files to infer intent.

### Writing tests

A new test must assert a behavioral invariant or a contract boundary. Do not write tests for
framework guarantees (Pydantic validation, SQLAlchemy defaults, FastAPI route registration),
trivial accessors, or the shape of mock call arguments.

# Code checks

Frontend work is finished only when both of these pass, from `frontend/`:

    npm run typecheck    # tsc --noEmit
    npm run check        # biome check .

`npm run check:fix` applies the safe fixes and the formatting. Both run in CI
alongside `npm test` and `npm run build`.

Rules:
- Never write a bare suppression. A Biome one is
  `// biome-ignore lint/<group>/<rule>: <reason>` on the line above the thing it
  suppresses — which for a JSX attribute finding is the attribute, not the
  element — and it must be a single comment line, since a second `//` line above
  it breaks the attachment.
- Disabling a rule is a decision and belongs in `biome.jsonc` with a comment
  saying why, never in a scatter of inline ignores.
- `noUncheckedIndexedAccess` is on: `array[i]` and `record[key]` are
  `T | undefined`. Narrow them; do not cast the undefined away.
- `!` is off in application code and allowed in `*.test.ts(x)`.
- A dialog is `Modal` (`src/Modal.tsx`), never a div wearing a click handler.

The same checks run as git hooks, which are per-checkout: a fresh clone has
none until `backend/.venv/bin/pre-commit install` and the same with
`--hook-type pre-push` have been run once. See the header of
`.pre-commit-config.yaml`.

`.claude/settings.json` runs two of them earlier still, so an agent meets its
own errors rather than handing them to the next gate. Editing a `backend/*.py`
file reformats it and applies ruff's safe fixes; anything left unfixable comes
back as a message. Stopping runs basedpyright over the backend and refuses the
stop while it reports errors; it is skipped when no backend file has changed
since it last passed (`.claude/hooks/basedpyright-stop.sh`). Both are visible
and editable through `/hooks`. The frontend has no hook of its own: `tsc` would
double the wait on every stop, and `npm run typecheck` is already a step of
finishing frontend work.

Backend work is finished only when both of these pass, from `backend/`:

    uv run ruff check .
    uv run basedpyright   # standard mode; only alembic/ is outside it

Both run in CI alongside `uv run pytest`.

Rules:
- Annotate return types on public functions.
- Never write a bare `# type: ignore` or `# pyright: ignore`. It is always
  `# pyright: ignore[specificCode]` with a comment saying why, and it goes on
  the line the checker reports — for a wrapped call, the argument's line, not
  the call's.
- Do not work around a checker error by casting to `Any` or widening a
  parameter to `object`. Narrow the value, make the function generic, or state
  the precondition the callers already hold.
- `app/`, `../scripts/` and `tests/` are the gated scope; only `alembic/` is
  excluded, in `pyproject.toml`, which says why.
- A test that needs a model builds the real one — `Tournament()`, `Rule()` —
  and sets the fields it cares about. A declarative model constructs fine
  without a session, so a hand-written stand-in buys nothing and costs the
  suite its type: it keeps passing after the field it imitates is renamed.
- A column typed `Mapped[X | None]` is `X | None` at every read. Where a guard
  earlier in the request already settled it, bind the narrowed value to a local
  and use that, rather than re-reading the attribute.
- No blocking I/O inside an `async def` — no `requests`, no bare `open()`, no
  `time.sleep`. Ruff's `ASYNC` rules gate this.
- The MCP layer (`app/mcp_server/`) holds no business logic: one tool, one v1
  operation, input forwarded as set, answer returned as is. Anything a tool
  would need to decide belongs in the console route or in v1.
- No `assert` in `app/`. `-O` strips it, and every one of these guards is
  load-bearing; raise instead. `assert` in `tests/` is fine and expected.
- Never commit a database dump or a `.env`. `.gitignore` covers both and
  gitleaks gates the history, including a rule for the password-hash shape
  `auth.hash_password` emits.
- A module the backend imports is declared in `pyproject.toml` by its own name,
  never left to arrive as another package's extra. `uv run deptry .` answers
  whether that still holds.

Two more checks report without gating, because neither can be trusted to be
right without a human reading the answer:

    uv run deptry .    # declared-but-unimported, imported-but-undeclared
    uv run vulture     # dead code; see the [tool.vulture] comment first

`deptry` runs in CI's non-blocking `audit` job, so a dependency change that
does not match the imports is visible without breaking a deploy. `vulture` runs
nowhere but by hand — after deleting a feature is when it has something to say.

# Floor module (tournament day)

`backend/app/floor/` has a hard boundary, enforced by
`tests/floor/test_floor_boundary.py`.

- `app.floor` imports from the rest of `app` only: `db`, `auth`, `errors`,
  `i18n`, `config`.
- The one exception is `app/floor/adapters/office.py`, the only floor file that
  reads office modules. Floor code gets entrants through `app.floor.roster`
  and never queries `Registration`, `Team` or any payment table.
- Nothing outside `app.floor` imports it, except `main.py` mounting its router.
- `app.floor.engine` is pure: standard library only, no I/O, no clock. Inputs
  and outputs are frozen dataclasses.
- Floor tables are prefixed `floor_` and live in `app/floor/models.py`. No
  floor column is added to `Tournament`, `Discipline` or `Registration`.
- Test scope for floor work is `tests/floor`. Engine tests use Hypothesis and
  no database.

# Openspec

`openspec/changes/archive/` is superseded history, not current behavior. The authoritative
state lives in `openspec/specs/`. Do not consult the archive unless explicitly asked to
reconstruct why a past decision was made.
