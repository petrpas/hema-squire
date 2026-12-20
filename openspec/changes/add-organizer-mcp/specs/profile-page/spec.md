## ADDED Requirements

### Requirement: The API tab shows how to connect
The API tab SHALL show, below the token list, how to use a token: the `claude mcp add` command for the server at `/api/mcp` reading the token from `${HSQ_TOKEN}`, the equivalent `.mcp.json` entry, and a link to the v1 reference at `/api/v1/docs`. Each snippet SHALL have a copy control. None SHALL contain a token.

#### Scenario: The command is copied
- **WHEN** an organizer copies the connection command from the API tab
- **THEN** the clipboard holds `claude mcp add --transport http hsq <address>/api/mcp --header 'Authorization: Bearer ${HSQ_TOKEN}'`, with this deployment's address and no token
