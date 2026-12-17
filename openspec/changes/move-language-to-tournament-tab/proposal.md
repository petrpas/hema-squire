## Why

The tournament's communication language is the one Setup **setting** that writes the moment it is picked, with no save control and no confirmation: it sits on `OTHER`, a tab of **actions**, and took that tab's "acts at once" behaviour to fit there. In production the owner changed it and read the result as "nothing happened" — there is nothing that says it was written. On a tournament published before the account holder became mandatory (Na Duel! 2026) the same pick is refused `setup_incomplete`, and the section says only "Jazyk se nepodařilo změnit." without naming what is missing.

## What Changes

- The communication language leaves `OTHER` and becomes its own section on `TOURNAMENT`, saved by that tab's one save control like every other setting: picking a language counts as an unsaved change and is written only by Save.
- `OTHER` carries only actions again — the mode section (with its dialog), console team access, the danger zone — so "One save control per tab" holds without a setting-shaped exception.
- A console team member who is not the owner sees the language on `TOURNAMENT` stated but not editable (the server already refuses their change, design mail-language-follows-recipient D5); the section sends `language` only when it was changed, so a non-owner's save of the tab never carries it.
- A refused save of the language names what is missing and on which tab, through the save bar's existing failure report (`setup_incomplete` already renders that way for every other section).
- The stale `tournament-admin` rule that the communication language is not editable in Setup — contradicted since `localization` made it an editable setting — is corrected.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `setup-navigation`: `TOURNAMENT` gains the communication language; `OTHER` loses it; the "own control" scenario is replaced by one where the language is written by the tab's save control and stated read-only to a non-owner.
- `tournament-admin`: the Setup-editable list includes the communication language (owner only), replacing "SHALL NOT be editable in Setup" and its "not offered" scenario.

## Impact

- Frontend only: `frontend/src/setup/LanguageSection.tsx` (instant apply → section saver on the `tournament` tab), `SetupPanel.tsx` (placement), its test, locale strings for the non-owner statement.
- No backend, API, migration or export change: `PATCH /api/tournaments/{slug}` already accepts `language` and already refuses a non-owner's change.
