## Why

An organizer who scripts Squire, or whose agent drives it, needs an API that does
not break under them. Squire's API today is the console's private interface: 177
routes shaped by the screens, changing whenever a screen does, undocumented, and
admitting only browser sessions. The owner decided (2026-12-20) to offer a
**versioned REST API** as the contract, not just the MCP tools, so that scripts
survive Squire's evolution and the MCP server (`add-organizer-mcp`) rides on the
same contract. The console must stay free to change.

## What Changes

- **`/api/v1`**: a curated, documented, versioned API with its own OpenAPI document
  and docs page. It admits a session or a personal access token (`add-api-tokens`).
  Every operation declares the area (setup or fencer data) and level (read or
  write) a token needs.
- **Adapters over the console API.** Each v1 operation authorizes the caller,
  translates the request to the console's internal route, calls it in-process,
  and translates the answer back. Validation, refusals, side effects and mails are
  the console's own, so v1 cannot behave differently. The console API can change.
  Only the adapter follows it.
- **What v1 offers**:
  - **setup**: the organizer's tournaments (drafts included), creating a draft,
    reading the setup with what is still missing for publication, changing it,
    features, mode, disciplines, exclusivity, extra items, discount codes, the
    discipline taxonomy and the account's setup suggestions;
  - **fencer data**: the fencer list and export tables, summary, revenue, JSON and
    roster PDF/PNG; the import pipeline (upload, HR matching, deduplication,
    verdicts, issuing) and its running operations; reading payments.
- **What v1 does not offer**: publishing, cancelling or deleting a tournament,
  ownership and team, the Fio token, logo and cover upload, Google Sheets export,
  clearing an import, writing payments, restore. These stay in the browser. Each
  is recorded with its reason.
- **A stable contract.** v1 changes only additively. A committed snapshot of the v1
  OpenAPI document is compared in CI, and a removal, a new required input, a
  narrowed type or a removed enum value fails the build. A breaking change means
  `/api/v2`. v1 is then served at least six months longer and says so in a
  `Sunset` header.
- **One refusal envelope.** Every v1 refusal carries a stable code, its parameters
  and a one-line English hint.
- **Every field is described.** Every v1 field and enum value carries a
  description, checked in CI. That is the semantics an agent reads.
- **Every console route is classified.** A registry states for each internal route
  whether v1 offers it or why not. An unclassified route fails CI, so a new screen
  feature forces the question "does the API need this?".

## Capabilities

### New Capabilities

- `public-api`: the versioned public API. Its address, documentation, what it
  offers and withholds, its equivalence to the console, its refusals, its files
  and long-running work, its compatibility promise, and the classification of
  console routes.

### Modified Capabilities

None. Console behaviour is unchanged. The API reaches it only through adapters.

## Impact

- Backend: a new package `app/api_v1/` (sub-application mounted at `/api/v1`,
  adapters, v1 models with descriptions, the route registry, the error
  translation, an in-process loopback client and its credential in `app/auth.py`).
- Tests: OpenAPI snapshot and compatibility check, registry coverage over
  `app.routes`, description lint, adapter tests per operation, schemathesis over
  v1.
- No Caddy change: `/api/*` is already proxied. No model change. No frontend
  change.
- Depends on `add-api-tokens`.
