## Why

An organizer cannot see what Squire has written to a fencer. When someone says no payment request came, there is nothing to check, and a message to everyone starts with collecting addresses by hand.

## What Changes

- The console gains a **Mail** phase between Payments and Queue, on every tournament.
- It lists the tournament's registrations with the fencer or team and, on a second line, the address, each with a copy button. Beside it stand the messages sent and a preview of the open one. The operations panel stays on the right.
- Every message about a registration is kept with its text and delivery state until twelve months after the tournament. Personal manage links are left out of the kept text, and attachments are kept by name only.
- An action copies the addresses of all listed registrations, ready for the organizer's own mail client.
- **BREAKING** for owners: the organizer data terms change, so they are accepted again.

Not in this change: writing or sending mail from the console, resending a message, and keeping copies of the organizer's own mail (planned as `add-mail-archive`).

## Capabilities

### New Capabilities
- `mail-console`: the Mail phase, meaning who is listed, which messages are shown and how, and copying addresses.

### Modified Capabilities
- `etl-console`: the phase order gains Mail between Payments and Queue, offered on every tournament.
- `outgoing-mail`: a message about a registration leaves a readable record without personal links.
- `data-retention`: the records are removed twelve months after the tournament.

## Impact

- Depends on `add-tournament-contact-email`, which touches the same message composition and should be implemented first.
- Backend: `models.py` with one migration, `emails.py`, `outgoing.py`, a new `routers/mail_api.py`, `retention.py`, `account_deletion.py`, tournament deletion, the v1 route registry.
- Frontend: `Console.tsx` (phase list), a new `src/mail/` directory, `api.ts`, both locale files.
- Privacy page, organizer data terms and their version, `records-of-processing.md`, `docs/emails.md`.
- Messages sent before the deployment have no record and are not shown.
