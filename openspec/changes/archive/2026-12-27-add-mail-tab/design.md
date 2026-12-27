## Context

See proposal.md for the motivation. `outgoing_mail` is a delivery queue: it knows neither tournament nor registration, its body is nulled on completion because it may carry keys, and rows go after 30 days. Registration messages come from `emails._letter`, plus one direct `build_message` in `send_substitution`. The console draws a phase as a view of its own beside the operations rail, as Queue does.

## Goals / Non-Goals

**Goals:** a record that cannot leak a key; a shape the planned archive can add its own messages to.

**Non-Goals:** composing, resending, open tracking, bounce processing, rendering HTML.

## Decisions

**D1. A table of its own, `mail_records`.** Tournament, nullable registration, recipient, subject, text, attachment names, created, sent and failed times, last error. `outgoing_mail` gains a nullable `record_id`. Keeping the text in `outgoing_mail` instead would weaken the rule that a finished row holds no body and would need two retention periods in one table. The archive can later add records that were never in the queue.

**D2. The recorded text is composed, not scrubbed.** `_letter` knows the body before it appends the manage link, so the record is built from that body with a localized note where the link goes. Searching finished text for keys would fail open whenever a link's shape changed.

**D3. Queueing a letter takes its record along.** The sends call one helper that builds the message and its record and hands both to the mailer, in place of `mailer.send(_letter(...))`. The queue's `send` takes an optional record; the transport's interface is unchanged. The departing fencer's message goes through the same helper, marked as carrying no manage link. A test drives every registration send and fails for one that leaves no record.

**D4. Delivery updates the record in the queue row's own commit.** `_deliver_one` writes the sent or failed time and the error to both, so they cannot disagree.

**D5. Two reads.** `GET /{slug}/mail` answers the rows and all messages without text; `GET /{slug}/mail/{id}` answers one text. The list stays small, and search and filters run in the browser, as they do elsewhere in the console. In the v1 registry both are recorded as not offered: message texts are personal correspondence, and no tool has asked for them.

**D6. The address comes from where messages take it.** Registrations use `emails.recipient`. A row without a registration, on a manual tournament, uses the address the fencer list resolves for it. A second rule would let the copied list differ from where Squire writes.

**D7. Layout.** `src/mail/`: `MailPhase` (data, selection), `RecipientList`, `MessageList`, `MessagePreview`, `MailRail`. Three columns: list, messages above preview, rail. `CopyButton` is reused; addresses are joined with a comma and a space. Copying them all goes through `CopyAddressesDialog`, which asks for every discipline or one. Without a clipboard no copy control is offered, as elsewhere.

```
| recipients        | messages            | operations      |
| name / team       |---------------------| copy addresses  |
| address    [copy] | preview             | count, advice   |
```

## Risks / Trade-offs

- [The organizer's team reads what was written to fencers] → It concerns their own event, for which the organizer is controller. The terms and the privacy page say so.
- [The replicated database grows] → Text only, a few kilobytes a message, and no attachments.
- [An organizer pastes every address into `To`] → The panel advises blind copy; Squire cannot enforce it.
- [An address is erased, but its owner is named in someone else's message] → The record goes at twelve months. The same name stays on held rosters by an existing decision.

## Migration Plan

One additive migration: a table and a nullable column. Nothing is backfilled, because finished messages no longer have a body. The terms version is raised in the same release, and owners accept it when they next open a console.
