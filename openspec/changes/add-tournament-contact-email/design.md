## Context

See proposal.md for the motivation. All registration messages are built by `emails._letter`, except the one to a departing fencer in `send_substitution`, which calls `build_message` directly. `build_message` sets only `From`, `To` and `Subject`. The Profile page already has a confirm-from-the-new-mailbox flow (`PendingEmailChange`, `routers/accounts.py`), and `OTHER` in Setup is owner-only and holds sections that act through their own controls.

## Goals / Non-Goals

**Goals:** one function answers "where do replies go"; no copy of the owner's address to fall out of date.

**Non-Goals:** a per-message or per-language address; several addresses; detecting bounces; a public contact.

## Decisions

**D1. The default is derived, not stored.** `Tournament.contact_email` is nullable, and null means the owner's account address. `emails.contact_address(tournament)` is the only reader. The alternative, copying the creator's address at creation, would leave a former owner receiving fencers' questions after a transfer, would go stale on an address change, and would need a backfill. The derived form needs none of that: existing tournaments get the default from the empty column.

**D2. The default needs no confirmation.** An account exists only once its address is verified. Only an address that differs from the owner's goes through a link.

**D3. A pending change is its own table.** `pending_contact_emails`: one row per tournament (unique), new address, SHA-256 of the key, created and expiry times, the shape of `PendingEmailChange`. Reusing that table would mix a change of identity with a tournament parameter. The key travels in the URL fragment. Inspect and confirm are separate calls, so that a mail scanner opening the link confirms nothing. Lifetime is the one the account flow uses.

**D4. Routes of their own, outside `PATCH /{slug}`.** `GET`, `PUT` and `DELETE /{slug}/contact-email` for the owner, plus public inspect and confirm by key. A patch that stores something other than what it was given would be surprising, and `TournamentOut` stays unchanged. `PUT` and the two public routes are rate-limited, because `PUT` mails an arbitrary address. In the v1 registry they are recorded as not offered: the change is completed from a mailbox.

**D5. Refused addresses.** The address in `settings.email_sender`, and anything at the domain in a new setting `mail_archive_domain`, default `mail.hemasquire.eu`. The archive itself comes with a later change; refusing its domain now means no stored address has to be revisited then.

**D6. Headers are set in one place.** `build_message` gains optional `reply_to` and `sender_name` and always sets `Auto-Submitted: auto-generated`. The sender name goes through the standard library's address formatting, which encodes diacritics and drops line breaks. `_letter` passes both, and so does the departing fencer's message. The sentence about replying is added next to the tournament link, in the message's language, with the event wording where `_worded` calls for it.

**D7. Section.** `setup/ContactEmailSection.tsx`, between `SettingsSection` and `TeamSection`. It saves through its own control, as everything on `OTHER` does, and is not part of the tab save. The explanation of what arrives at the address is a `HelpHint` on the heading, the marker other Setup sections use; who sees the address stays in plain sight, since it is a disclosure and not help.

## Risks / Trade-offs

- [The owner's private address is shown to entrants without their having typed it] → This is the chosen default. The section says so, and the privacy page states it.
- [Some automatic replies ignore the marking and reach the organizer] → They arrive in an ordinary mailbox; nothing of Squire's receives them, so nothing can loop.
- [A filter dislikes `Reply-To` differing from `From`] → Usual for transactional mail. Verified with a real delivery before the change is closed.

## Migration Plan

One additive migration: a nullable column and a table. Rolling the code back leaves both unused.
