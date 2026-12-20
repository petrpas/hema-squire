## Why

The organizers who asked for this use Claude Code. They want to say "create the
spring tournament like last year's, longsword men and women at 600 Kč, rental 100"
or "import this table and show me the duplicates", and have the agent do it
against Squire, without clicking through Setup and the console. The versioned API
(`add-public-api-v1`) gives scripts a contract. An agent also needs the operations
offered as MCP tools it can discover, with their meaning attached, and guidance
that keeps it from inventing what Squire does. The brief
`openspec/mcp_interface.md` was itself a warning here: it described the payment
window and the mode wrongly, which is exactly what an agent left to its own
knowledge would do.

## What Changes

- **A remote MCP server at `/api/mcp`** (streamable HTTP, stateless), authenticated
  by a personal access token (`add-api-tokens`). It is connected with
  `claude mcp add --transport http hsq https://hemasquire.eu/api/mcp --header 'Authorization: Bearer ${HSQ_TOKEN}'`.
- **Tools stand one-to-one for v1 operations and do nothing else.** Each tool
  calls its v1 operation in-process with the caller's token and answers what v1
  answers. Its input is the v1 model, with its descriptions. The MCP layer holds
  no rule, composes no operations and interprets nothing. What it offers follows
  v1, and a v1 operation without a tool must state why.
- **Reads and decisions are separate tools.** Decisions about people (deciding a
  deduplication group, adding or changing a matching or edit rule, issuing
  registrations) and every delete are their own tools, marked destructive. The
  server instructions tell the agent to present a proposal and call such a tool
  only after the organizer agrees. Claude Code's own confirmation of tool calls is
  the approval, as the owner decided.
- **Files go by address.** An import upload or an export answers the v1 address
  and a ready `curl` command using `$HSQ_TOKEN`. The agent runs it in its shell. The
  token itself is never in a tool's answer.
- **Server instructions** carry Squire's glossary (terms Squire uses differently
  from common HEMA usage) and the rules: read state through the tools before
  changing it, rely on no earlier session or general knowledge, say plainly when
  Squire has no tool for something, and report what the server answered rather
  than what was asked.
- **Refusals** come back as tool errors carrying v1's code and hint.
- **No personal data is kept by the MCP layer.** It logs tool name, token and
  outcome, never arguments or results.
- **The Profile API tab** shows the connection command, the `.mcp.json` snippet
  with `${HSQ_TOKEN}`, and a link to the v1 reference.

## Capabilities

### New Capabilities

- `organizer-mcp`: the MCP server. Its address and authentication, the tool set
  and its one-to-one tie to v1, read and decision tools and their marking, files
  by address, the server instructions and glossary, refusals, and logging.

### Modified Capabilities

- `profile-page`: the API tab also shows how to connect Claude Code and links the
  v1 reference.

## Impact

- Backend: new dependency `mcp` (official Python SDK, declared in `pyproject.toml`);
  `app/mcp_server/` (FastMCP instance, tools, instructions, glossary); mounting in
  `main.py` with the session manager run inside the existing `lifespan`; a token
  check at the mount. The registry of `add-public-api-v1` gains the tool for each
  operation.
- Frontend: the connection section on the Profile API tab.
- `CLAUDE.md`: the rule that the MCP layer holds no business logic.
- No Caddy change: `/api/*` is already proxied. No model change.
- Depends on `add-api-tokens` and `add-public-api-v1`.
