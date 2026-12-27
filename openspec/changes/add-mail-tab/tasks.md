## 1. Records

- [ ] 1.1 Add `mail_records`, `outgoing_mail.record_id` and the migration; verify upgrade and downgrade on a copy of the development database
- [ ] 1.2 Compose the recorded text beside the message and queue both through one helper used by every registration send; verify with a test that each such send leaves one record and account mail none
- [ ] 1.3 Verify with a test that no record of a guest's message contains the key or link, waiting or sent, and that the localized note stands in its place in both languages
- [ ] 1.4 Carry sent, failed and last error to the record during delivery; verify in `test_outgoing_mail.py` for success, retry, giving up and rollback

## 2. Erasure and retention

- [ ] 2.1 Delete the records addressed to an erased account; verify in `test_account_deletion.py`
- [ ] 2.2 Delete records in `prune_tournament` and with their tournament, and leave them out of the 30-day pass; verify in `test_retention.py` and a tournament deletion test

## 3. API

- [ ] 3.1 Add `GET /{slug}/mail` with rows and messages; verify population, order, contact address, missing address and departed recipient with tests, on an automatic and a manual tournament
- [ ] 3.2 Add `GET /{slug}/mail/{id}`; verify that another tournament's message is not found and that an account without console access and a token are refused
- [ ] 3.3 Record both routes in the v1 registry as not offered; verify the registry test passes

## 4. Console

- [ ] 4.1 Add the `mail` phase between `payments` and `queue` with its label in both languages; verify in `consolePhases.test.tsx` that every kind of tournament offers it in that place
- [ ] 4.2 Build the recipient list with search, discipline filter and copy control; verify with component tests, a row without an address and a non-live row included
- [ ] 4.3 Build the message list and preview; verify with tests for no selection, a selected row, each delivery state and a withheld link
- [ ] 4.4 Build the operations panel with the copy action, counts and blind copy advice; verify with tests that the copied text follows the filter, skips non-live rows and holds a shared address once
- [ ] 4.5 Add the narrow layout; verify in a browser at 360px, 768px and desktop width, in both skins, that nothing scrolls sideways
- [ ] 4.6 Verify `npm run typecheck`, `npm run check` and `npm test` pass

## 5. Documents

- [ ] 5.1 Update the privacy page and organizer terms in every language, raise `ORGANIZER_TERMS_VERSION`, and update `records-of-processing.md` and `docs/emails.md`; verify the privacy tests pass and an owner is asked to accept again
- [ ] 5.2 Verify `uv run ruff check .`, `uv run basedpyright` and the affected backend tests pass
