## 1. Server

- [x] 1.1 Add `mcp` to `pyproject.toml` (minor range pinned) and check `uv run deptry .`
- [x] 1.2 `app/mcp_server/`: FastMCP instance (stateless, JSON responses, instructions), mounted so the endpoint is exactly `/api/mcp`, session manager run inside `lifespan` in `main.py` (D1)
- [x] 1.3 Token check wrapper at the mount: `401` with the token code for no token, a session, an unknown or an ended token (D2)
- [x] 1.4 Loopback call helper: forward the caller's bearer to the v1 operation, return its JSON, raise a tool error from v1's envelope (D3)
- [x] 1.5 Per-call log line (tool, token id, outcome, duration) and no payload logging (D8)

## 2. Tools

- [x] 2.1 Setup tools, one per v1 setup operation, with v1 input models, `exclude_unset` forwarding, permission prefix in the description and annotations (D4, D5)
- [x] 2.2 Data read tools: fencer list, export tables/summary/revenue, import status, duplicate groups, issue preview, rules and journal, operations, payment reads, redemptions
- [x] 2.3 Decision and delete tools, marked destructive: decide duplicate group, add/update/delete rule, issue registrations, the deletes (D5)
- [x] 2.4 File tools: `upload_import` and the exports answer method, url and a `curl` reading `$HSQ_TOKEN` (D6)
- [x] 2.5 Registry: `tool=` or `no_tool=` per v1 operation; test both directions

## 3. Instructions and glossary

- [x] 3.1 Write the instructions (rules from the spec) in `app/mcp_server/instructions.md`
- [x] 3.2 Write the glossary from `openspec/specs/`, each entry citing its spec (D7)
- [x] 3.3 Owner review of the glossary before release

## 4. Profile

- [x] 4.1 Check that Claude Code expands `${HSQ_TOKEN}` in a header for the CLI form and for `.mcp.json`; pick the form the Profile leads with (D6) — CLI form verified on 2.1.345, Profile leads with it; `.mcp.json` per docs (see design, Implementation notes)
- [x] 4.2 API tab: connection command, `.mcp.json` snippet, link to `/api/v1/docs`, each with a copy control, built from the deployment's public address; locale strings

## 5. Tests

- [x] 5.1 Over HTTP: initialize, list tools and call a read tool with a token; refused without a token, with a session, and with an expired token
- [x] 5.2 A one-field update through the tool leaves other fields unchanged
- [x] 5.3 A read-only token's write tool call returns the tool error with `token_permission_missing` and its hint
- [x] 5.4 Annotations: every decision tool named by the spec is destructive and every read tool is read-only
- [x] 5.5 File tools contain no token and a `curl` using `$HSQ_TOKEN`
- [x] 5.6 Reading the fencer list logs no name from it

## 6. Docs and checks

- [x] 6.1 Add the MCP rule to `CLAUDE.md` (D9)
- [x] 6.2 `uv run ruff check .`, `uv run basedpyright` from `backend/`; `npm run typecheck`, `npm run check` from `frontend/`
- [ ] 6.3 By hand with Claude Code against a local server: create a draft from one sentence, add disciplines and a rental, import a table, review duplicates with the agent proposing and the organizer confirming, download a roster with `curl`
