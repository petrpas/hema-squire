# organizer-mcp Specification

## Purpose
A remote MCP server at `/api/mcp` that lets an organizer's own agent (Claude Code) set up a tournament and work its fencer data through the public v1 API, with the organizer's personal access token. Each tool stands for one v1 operation; the server adds no behavior of its own.

## Requirements
### Requirement: An MCP server is served at /api/mcp to token holders
Squire SHALL serve a Model Context Protocol server at `/api/mcp` over streamable HTTP, without server-held sessions. It SHALL admit only a personal access token (`api-tokens`) presented as a bearer credential. A request without one, or with a session, an ended token or an unknown token, SHALL be refused with `401` and the token code (`token_expired`, `invalid_token`, `token_not_accepted`) before any tool is listed or called.

#### Scenario: Claude Code connects with a token
- **WHEN** an organizer adds the server to Claude Code with a live token in the `Authorization` header
- **THEN** Claude Code lists Squire's tools

#### Scenario: An expired token is refused at the door
- **WHEN** Claude Code connects with a token past its expiry
- **THEN** the connection is refused with `401 token_expired`

### Requirement: A tool stands for one v1 operation and does nothing else
Each tool SHALL call exactly one v1 operation (`public-api`) with the caller's token and answer what that operation answers. A tool's input SHALL be that operation's v1 input, with its field descriptions. A tool SHALL NOT apply a rule, choose between operations, combine operations or reword an answer. Every v1 operation SHALL have a tool or a recorded reason why not. A tool without a v1 operation SHALL fail the build.

#### Scenario: A tool's effect is the operation's
- **WHEN** the agent changes a discipline's price through its tool
- **THEN** the effect, the record of the write and the answer are those of the v1 operation called with the same input and token

#### Scenario: An omitted field stays
- **WHEN** the agent calls the tournament update tool naming only the city
- **THEN** only the city changes

#### Scenario: A new v1 operation forces a decision
- **WHEN** a developer adds a v1 operation without a tool or a recorded reason
- **THEN** the coverage check fails and names it

### Requirement: Reads, writes and decisions about people are told apart
Every tool SHALL state in its description the token area and level it needs. A tool that only reads SHALL be marked read-only. A tool that deletes, decides a deduplication group, adds, changes or deletes a matching or edit rule, or issues registrations SHALL be marked destructive, and SHALL be a tool of its own, separate from any tool that reads the material the decision is about.

#### Scenario: Deciding duplicates is its own call
- **WHEN** the agent reads the deduplication groups
- **THEN** no group is decided until the agent calls the decision tool, which Claude Code marks as destructive when asking the organizer to allow it

### Requirement: Files go by address
A tool standing for an import upload or for a file export SHALL answer the v1 address and a `curl` command that performs it with the token read from the `HSQ_TOKEN` environment variable. No tool's answer SHALL contain a token.

#### Scenario: The agent downloads a roster
- **WHEN** the agent asks for a discipline's roster PDF
- **THEN** the tool answers an address and a `curl -H "Authorization: Bearer $HSQ_TOKEN" -o …` command, and no token

### Requirement: The server instructs the agent to rely on Squire alone
The server SHALL give the agent instructions saying that it SHALL:

- read a tournament's current state through the tools before changing it, and rely on no earlier session, memory or general HEMA knowledge for what Squire does;
- read Squire's terms by the glossary the instructions carry, where they differ from common HEMA usage;
- say plainly that Squire does not do something when no tool offers it;
- report what the tool answered (normalised values, refusals) rather than what it asked for;
- present a proposal and call a destructive tool only after the organizer agrees;
- leave publication, cancellation, deletion, the team, the Fio token and payments to the organizer in the browser.

The instructions SHALL be given in Czech to an account that reads Czech and in English otherwise.

The glossary SHALL be written from the specifications in `openspec/specs/` and reviewed by the owner. It SHALL NOT be generated.

#### Scenario: A missing feature is named as missing
- **WHEN** the organizer asks the agent to publish the tournament
- **THEN** the instructions have told the agent that publication is the organizer's, in the browser, and no tool offers it

### Requirement: Refusals reach the agent with their code and hint
A v1 refusal SHALL come back as a tool error carrying the v1 code, its parameters and its hint.

#### Scenario: A read-only token tries to write
- **WHEN** a token with setup at *read* is used to add a discipline
- **THEN** the tool error carries `token_permission_missing`, naming `setup` and `write`, with its hint

### Requirement: The MCP layer keeps no personal data
The MCP layer SHALL log for each call only the tool, the token's identifier, the outcome and the duration. It SHALL NOT log, cache or store tool arguments or answers.

#### Scenario: An import's names are not logged
- **WHEN** the agent reads the fencer list through the MCP server
- **THEN** the server log carries the tool name, the token id and the outcome, and no name from the list

