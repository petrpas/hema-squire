## Why

A fencer who answers a payment request or a notice of losing their seat writes to `noreply@hemasquire.eu`: no message carries a `Reply-To`, and none states an address of the organizer, although several promise that the organizer will be in touch. The question never reaches the person who can answer it.

## What Changes

- A tournament has a **contact address**. Unless the owner sets another, it is the owner's own account address, so a new tournament has the address of the organizer who created it.
- Every message about a registration carries it as `Reply-To`, shows the tournament's name as its sender, and says in its text that a reply reaches the organizer.
- The owner sets another address in Setup, on `OTHER`, directly above console team access. It takes effect once confirmed through a link mailed to it.
- Every message Squire sends is marked as automatic, so that out-of-office replies are not provoked.
- Account mail (verification, password, tokens, deletion) carries no contact address.

Not in this change: showing the address on the public tournament page, and keeping replies in Squire. Replies go straight to the organizer's mailbox.

## Capabilities

### New Capabilities
- `tournament-contact-email`: where replies to a tournament's messages go, its default, and how another address is set and confirmed.

### Modified Capabilities
- `setup-navigation`: `OTHER` gains the contact address section, between the tournament mode and console team access.
- `outgoing-mail`: registration messages carry the contact address and the tournament's name; every message is marked automatic.
- `data-retention`: an unconfirmed address change is deleted once expired.

## Impact

- Backend: `emails.py`, `mail.build_message`, `models.py` with one migration, tournament routes, `account_deletion.py`, `retention.py`, both locale files, the v1 route registry.
- Frontend: a section in `src/setup/`, a confirmation screen with its route, both locale files.
- Privacy page and `docs/privacy/records-of-processing.md`: the contact address is disclosed to the tournament's entrants. `docs/emails.md`: replies.
- No new dependency and no change to DNS or the SMTP provider.
