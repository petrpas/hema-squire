## Context

`add-api-tokens` gives a token admitted only by routes that declare an area and
level. `add-public-api-v1` gives those routes: a documented, versioned surface of
adapters over the console, with a registry of what it offers. This change puts an
MCP server in front of v1 for organizers who use Claude Code. Decisions (owner,
2026-12-20): Claude Code users are the audience, the scope is setup plus
import/export, and approval of decisions about people is Claude Code's own
tool-call confirmation, so Squire holds no pending state.

## Goals / Non-Goals

**Goals:**
- An agent can set up a tournament and drive an import and export end to end.
- The MCP layer cannot diverge from Squire, because it implements nothing.
- The agent is steered away from inventing Squire's semantics.

**Non-Goals:**
- OAuth and claude.ai connectors.
- Explanations of consequences computed by the backend (`add-setup-explanations`,
  later).
- `what_happens_if` dry runs and an LLM eval harness.
- Any operation v1 withholds.

## Decisions

### D1. Official SDK, stateless streamable HTTP under `/api`
`mcp` (official Python SDK), `FastMCP("Squire", stateless_http=True,
json_response=True, instructions=…)`, its `streamable_http_app()` mounted so that
the endpoint is exactly `/api/mcp` with no redirect. The SDK's
`streamable_http_path` is set to `/` and the app mounted at `/api/mcp`, or the
equivalent, verified with a request to the bare path. Its
`session_manager.run()` is entered inside the existing `lifespan` in `main.py`.
Under `/api` because Caddy already proxies `/api/*` and the SPA fallback never
sees it. JSON responses rather than SSE, because no tool streams and plain JSON
passes any proxy.

### D2. Authentication at the mount, not through the SDK's OAuth hooks
A small ASGI wrapper around the MCP app validates the bearer token with the same
function as `add-api-tokens` (prefix, hash lookup, ended or not) and answers `401`
with the token code otherwise. The SDK's `TokenVerifier` and `AuthSettings` are
not used: they advertise OAuth protected-resource metadata, which invites clients
to start an OAuth flow Squire does not offer. Permission per operation is v1's
business, not the mount's.

### D3. Tools call v1 through the loopback with the caller's token
The raw bearer is taken from the request in the tool's context and forwarded on
an `httpx.AsyncClient(transport=ASGITransport(app=root_app))` to the v1
operation. v1 admits the token itself, so the permission check, the per-token rate
limit and the activity record all happen exactly once, in v1. The tool returns
v1's JSON as structured content. On a non-2xx it raises a tool error built from
v1's envelope (code, params, hint).

### D4. Tool inputs are v1 models, forwarded as set
A tool's parameter is the v1 input model, so the JSON schema the agent sees, with
descriptions and bounds, is v1's own. The tool forwards
`model_dump(mode="json", exclude_unset=True)`. A full dump would send defaults for
every omitted field and turn a one-field PATCH into an overwrite. There is a test
for exactly this.

### D5. The tool set
Generated from the registry of `add-public-api-v1` would be "logic by
convention". The tools are written out, one per v1 operation, each a few lines.
The registry gains `tool="name"` or `no_tool="reason"` per v1 operation, and a
test ties the two directions. Naming: verbs the organizer would use
(`list_tournaments`, `create_draft`, `get_setup`, `update_tournament`,
`add_discipline`, `update_discipline`, `delete_discipline`, …, `upload_import`,
`start_matching`, `start_deduplication`, `list_duplicate_groups`,
`decide_duplicate_group`, `add_rule`, `issue_registrations`, `export_roster`, …).
No `upsert`: choosing between create and update is a decision, and the agent
makes it visibly.

Annotations: `readOnlyHint` on reads, `destructiveHint` on deletes and on the
decision tools named in the spec, `idempotentHint` on PUT-like updates. Each
description begins with the permission it needs, e.g. `[setup: write]`.

### D6. Files by address and `$HSQ_TOKEN`
`upload_import` and the file exports return
`{"method", "url", "curl"}`, with the curl command reading `$HSQ_TOKEN`. The
recommended configuration keeps the token in that environment variable, which
Claude Code expands in the server's header (`'Authorization: Bearer ${HSQ_TOKEN}'`
in single quotes, or `${HSQ_TOKEN}` in `.mcp.json`), so the MCP connection and the
agent's `curl` use one secret that is in neither the config file nor any tool
answer. Before writing the Profile copy, check that Claude Code expands `${VAR}`
in headers for the scope the command writes to (user, project). If it does not
for the CLI form, lead with the `.mcp.json` form.

### D7. Server instructions and glossary
`app/mcp_server/instructions.md` (English) and `instructions.cs.md` (Czech, owner 2026-12-20) hold the rules from the spec and a
glossary. The glossary is written **from `openspec/specs/`**, each entry citing
its spec, and reviewed by the owner before release. Candidate terms: mode
(`registrations_kept_by`, `tournament-mode`), payment modes and deposit
(`payments`), reservation validity and the payment window (`seating-queue`,
`payments`), seating deadline and the queue (`seating-queue`), settled
(`payment-ledger`), tiers and qualification (`qualification-criteria`),
discipline exclusivity, features, draft vs published and what publication fixes
(`tournament-publication`), issuing (`imported-registrations`), rules and
verdicts (`edit-rules`). The brief's own glosses of the payment window and the
mode were wrong, which is why entries cite and are reviewed.

### D8. Logging
One structured line per call: tool, token id, outcome code, duration. Arguments
and answers are never logged. The SDK's own request logging is set to a level
that does not print payloads.

### D9. CLAUDE.md
Add under the backend rules: "The MCP layer (`app/mcp_server/`) holds no business
logic: one tool, one v1 operation, input forwarded as set, answer returned as is.
Anything a tool would need to decide belongs in the console route or in v1."

## Risks / Trade-offs

- [The agent decides people's identities because the organizer auto-approves
  tools] → Decision tools are separate and marked destructive, and the
  instructions require a proposal first. The Profile copy recommends allowing the
  read tools permanently and leaving the rest to confirmation. Beyond that, by the
  owner's decision, it is the organizer's choice, and the activity record shows
  what the token did.
- [Fencer-authored text in the agent's context with write tools (prompt
  injection)] → A token's data level is chosen per token. Claude Code confirms
  writes. Reads and decisions are split. Residual risk is accepted with the
  organizer as controller.
- [~40 tools are a lot of context] → Descriptions are short. The reference text
  lives in the v1 field descriptions, which only enter context through a tool's
  schema.
- [SDK churn] → The MCP surface is small and stateless. Pin a minor range and
  cover it with a test that lists tools and calls one over HTTP.
- [Claude Code's env expansion differs by scope] → D6 checks before the Profile
  copy is written.

## Migration Plan

Deploy after `add-public-api-v1`, respecting `deploy/upcoming-openings.sh`. No
data. Rollback is a revert. Tokens and v1 keep working without the MCP server.

## Open Questions

Answered by the owner on 2026-12-20:
1. The endpoint is `/api/mcp` (not `/mcp` as in the brief), to avoid a Caddy
   change. Confirmed.
2. The server is named `hsq` in the suggested command. Confirmed.
3. The glossary terms listed in D7, written from the specs and reviewed before
   release. Confirmed; the review itself is task 3.3.
4. Instructions and glossary are **Czech and English**, not English only. The
   server gives the instructions in the language of the account the token
   belongs to (`instructions.cs.md` for Czech, `instructions.md` otherwise),
   swapped into the answer to `initialize` by a server middleware. Tool
   descriptions and v1 hints stay English.

## Implementation notes

- The SDK installed is `mcp` 2.4, where FastMCP is `MCPServer`
  (`mcp.server.mcpserver`); `stateless_http` and `json_response` are options of
  `streamable_http_app()`. Its session manager runs once per instance, so one
  is made for each run of the application's lifespan (the test suite runs the
  lifespan once per test). The endpoint is a Starlette `Route` at exactly
  `/api/mcp`, so the bare path answers without a redirect.
- D6 was checked on Claude Code 2.1.345 against a header-logging server: a
  server added with `claude mcp add … --header 'Authorization: Bearer
  ${HSQ_TOKEN}'` keeps the reference unexpanded in `~/.claude.json` and sends
  the variable's value when it connects. The `.mcp.json` form could not be
  exercised non-interactively (project servers wait for approval); the docs
  state that `headers` in `.mcp.json` expand. The Profile leads with the
  command. On a `401`, Claude Code does not fall back to OAuth when an
  `Authorization` header is configured.
- Arguments that fail the v1 input model are refused by the SDK before v1 is
  called, as a tool error in pydantic's words rather than v1's envelope. Every
  refusal v1 itself makes reaches the agent in v1's envelope.
