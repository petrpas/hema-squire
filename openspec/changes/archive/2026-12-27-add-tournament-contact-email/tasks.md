## 1. Address and confirmation

- [x] 1.1 Add `Tournament.contact_email`, the `pending_contact_emails` table and the migration; verify upgrade and downgrade on a copy of the development database
- [x] 1.2 Add `emails.contact_address` with the derived default; verify with tests for a new tournament, a transfer with and without a set address, a changed account address and an ownerless tournament
- [x] 1.3 Add the owner's `GET`, `PUT` and `DELETE /{slug}/contact-email` with rate limiting, refused addresses and the immediate return to default; verify with tests for each scenario in `tournament-contact-email`, a non-owner included
- [x] 1.4 Add the confirmation message in both languages and the public inspect and confirm routes; verify that inspect changes nothing and that a used, replaced, expired or post-transfer link is refused
- [x] 1.5 Record the new routes in the v1 registry as not offered; verify `tests/api_v1/test_v1_registry.py` passes

## 2. Messages

- [x] 2.1 Extend `build_message` with `reply_to`, `sender_name` and the automatic marking; verify with a test over a tournament name holding diacritics, a comma and a line break
- [x] 2.2 Pass both from `_letter` and the departing fencer's message, and add the reply sentence in both languages; verify with a test that every registration message carries the address and no account message does
- [x] 2.3 Verify the locale parity test passes and the sentence is absent where there is no contact address

## 3. Erasure and retention

- [x] 3.1 Remove an erased account's addresses from set and pending contact addresses; verify in `test_account_deletion.py`
- [x] 3.2 Delete expired pending changes in `prune_by_age`, and pending changes with their tournament; verify in `test_retention.py` and with a tournament deletion test

## 4. Frontend

- [x] 4.1 Add the API calls and `ContactEmailSection` above console team access, stating the address in force, its origin, a pending address and who sees it, with a `HelpHint` explaining in both languages what arrives there; verify with component tests for the default, set and pending states, a refused address and the help text
- [x] 4.2 Add the confirmation screen and its route in `routes.ts` and `App.tsx`; verify with tests for a live and a dead link
- [x] 4.3 Verify `npm run typecheck`, `npm run check` and `npm test` pass

## 5. Documents and delivery

- [x] 5.1 Update the privacy page in every language, `records-of-processing.md` and `docs/emails.md`; verify the privacy tests pass
- [x] 5.2 Verify `uv run ruff check .`, `uv run basedpyright` and the affected backend tests pass
- [x] 5.3 After deployment, send a registration confirmation (built and sent the same way as a reminder) to a Gmail address and reply to it; verify it arrives outside spam under the tournament's name and the reply reaches the contact address
