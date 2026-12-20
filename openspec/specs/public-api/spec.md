# public-api Specification

## Purpose
Squire's versioned public API for an organizer's scripts and AI agents, served at `/api/v1`: what it offers and withholds, how each operation stands for a console action, its one refusal envelope, how long work and files travel, and the checks that keep the contract compatible, described and complete.

## Requirements
### Requirement: A versioned public API is served at /api/v1
Squire SHALL serve a public API at `/api/v1`, with its OpenAPI document at `/api/v1/openapi.json` and a human-readable reference at `/api/v1/docs`, both readable without an account. Every v1 operation SHALL accept a session or a personal access token (`api-tokens`). Each operation SHALL declare and document the area (`setup` or `data`) and level (`read` or `write`) a token needs, and SHALL hold a token to it. Each SHALL hold either credential to the account's own console access.

#### Scenario: A token reaches v1
- **WHEN** a script calls `GET /api/v1/tournaments` with a token holding setup at *read*
- **THEN** it receives the account's tournaments, drafts included

#### Scenario: The reference names the permission
- **WHEN** someone reads an operation in `/api/v1/docs`
- **THEN** it states which area and level a token needs for it

### Requirement: What v1 offers
v1 SHALL offer, under the area named:

- **setup, read**: the tournaments the account can open in the console, drafts included; one tournament's setup with the list of what it still lacks for publication; its features; the discipline taxonomy; the account's setup suggestions; its discount codes;
- **setup, write**: creating a draft tournament; changing a tournament's fields, features and mode; adding, changing and deleting disciplines and extra items; setting discipline exclusivity; adding, changing and deleting discount codes;
- **data, read**: the fencer list; the export tables, summary and revenue; the JSON export; a roster as PDF or PNG; the import's state, its deduplication groups and its issuing preview; the matching and edit rules and their journal; the tournament's running and finished operations; the payments' transactions, credited and uncredited payments and order lines; discount code redemptions;
- **data, write**: uploading an import table; starting HR matching and deduplication; deciding a deduplication group; adding, changing and deleting a matching or edit rule; issuing registrations where the console issues them.

#### Scenario: Setup is read with what is missing
- **WHEN** a draft without a city and without discipline prices is read through v1
- **THEN** the answer carries its setup and states `city` and `discipline_prices` as missing for publication

#### Scenario: An import is driven end to end
- **WHEN** a script uploads a table, starts matching and deduplication, decides each group and reads the fencer list, all through v1
- **THEN** the fencer list reads as it would after the same steps in the console

### Requirement: What v1 withholds
v1 SHALL NOT offer publishing, cancelling or deleting a tournament; transferring or assigning ownership; the organizer team; recording or removing the Fio token; uploading or removing a logo or cover photo; Google Sheets export; clearing an import; recording, linking, confirming, reversing, refunding or deleting payments, or settling registrations; restoring an export; any account operation; any fencer-facing operation. These SHALL remain in the browser.

#### Scenario: Publication stays human
- **WHEN** a client looks for a publish operation in `/api/v1/openapi.json`
- **THEN** there is none, and the internal publish route refuses a token with `401 token_not_accepted`

### Requirement: A v1 operation does what the console does
A v1 operation SHALL have exactly the effect of the console action it stands for: the same validation, the same refusals, the same gates (a draft refuses data work, an owner owing the organizer terms is refused), the same mail, and the same records in Squire's journals. A v1 write SHALL answer the resulting state as the console would then read it, not the request echoed back.

#### Scenario: A draft refuses an import through v1
- **WHEN** a table is uploaded through v1 to a draft tournament
- **THEN** it is refused with the same code the console's upload receives

#### Scenario: A clipped value is visible
- **WHEN** a v1 write sets a value that the console normalises on save
- **THEN** the answer states the normalised value

### Requirement: Every v1 refusal carries a stable code and a hint
Every v1 refusal SHALL answer one envelope: a list of errors, each with a `code`, its `params`, the `field` where one applies, and a one-line English `hint`. Codes SHALL be stable snake_case names and part of the contract. The bare-string form the console API still uses in places SHALL NOT appear in v1.

#### Scenario: A permission refusal names what is missing
- **WHEN** a token with data at *read* calls a v1 data write
- **THEN** the answer is `403` with code `token_permission_missing`, params naming `data` and `write`, and a hint

#### Scenario: A console bare-string refusal is wrapped
- **WHEN** the console route behind a v1 operation refuses with a bare code
- **THEN** v1 answers the same code inside the envelope, with a hint

### Requirement: Long-running work is started and then read
A v1 operation that starts work the console runs in the background (import, HR matching, deduplication) SHALL answer `202` with the operation's identifier. v1 SHALL let the caller read that operation's state, progress and outcome.

#### Scenario: Matching is polled
- **WHEN** a script starts HR matching through v1
- **THEN** it receives an operation identifier at once and can read the operation until it states finished, with its outcome

### Requirement: Files travel as files
Uploading an import table SHALL take the file as `multipart/form-data`. A roster PDF or PNG and the JSON export SHALL answer the file itself, with its content type and a file name.

#### Scenario: A roster is downloaded with curl
- **WHEN** `curl -H "Authorization: Bearer hsq_pat_…" -o roster.pdf` calls the v1 roster operation for a discipline
- **THEN** a PDF is written, the same document the console would download

### Requirement: v1 changes only compatibly
Once deployed, v1 SHALL change only in ways an existing client cannot notice: new operations, new optional inputs, new output fields, new error codes, new enum values in outputs. Removing or renaming an operation, field or enum value accepted as input, making an input required, or narrowing a type SHALL NOT happen in v1. Such a change SHALL be made as `/api/v2`. v1 SHALL then be served at least six months longer, and its answers SHALL carry `Deprecation` and `Sunset` headers stating the date it ends.

#### Scenario: A breaking edit fails the build
- **WHEN** a developer removes a field from a v1 output model
- **THEN** the compatibility check against the committed v1 snapshot fails

#### Scenario: An added optional field passes
- **WHEN** a developer adds an optional input field to a v1 operation and updates the snapshot
- **THEN** the compatibility check passes

### Requirement: Every v1 field and value is described
Every field of every v1 input and output model, and every value of every v1 enum, SHALL carry a non-empty description stating its meaning in Squire's terms, where that differs from common HEMA usage included. A field without one SHALL fail the build.

#### Scenario: An undocumented field fails
- **WHEN** a v1 model gains a field without a description
- **THEN** the description check fails and names the model and field

### Requirement: Every console route is classified
Every route of the console API SHALL be recorded either as offered by a named v1 operation or as not offered, with a reason. A route without a record SHALL fail the build, and so SHALL a record naming a route that no longer exists.

#### Scenario: A new console route forces the question
- **WHEN** a developer adds a console route without recording it
- **THEN** the registry check fails and names the route
