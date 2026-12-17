## 1. Language section under the save bar

- [x] 1.1 Rework `frontend/src/setup/LanguageSection.tsx` into a section with its own saver on the `tournament` tab: local pick reset from `detail.language` on refetch, pending only while it differs, `flush` sends `{ language }` alone and reports a refusal through `saveFailureMessage` (design D1, D3, D5, D6)
- [x] 1.2 For a non-owner, state the language's name with a hint that only the owner changes it, and render no control (design D4)
- [x] 1.3 In `SetupPanel.tsx`, move the section from `OTHER` to `TOURNAMENT` after `OrganizersSection`, passing `isOwner` and the registry (design D2)
- [x] 1.4 Locale strings in `cs.json` and `en.json`: add the non-owner hint, drop `setup.language.failed`; update the comment in `LanguageSection.tsx` that cited the old "own control" scenario

## 2. Tests

- [x] 2.1 Rewrite `setup/languageSection.test.tsx`: a pick writes nothing and makes the tab pending; flushing sends only `language`; re-picking the stored value clears the pending count; a `setup_incomplete` refusal reports the missing item and its tab; a non-owner sees no select
- [x] 2.2 Check any Setup test that expects the language on `OTHER` (tab contents, OTHER has no save control) and align it with the delta spec

## 3. Finish

- [x] 3.1 `npm run typecheck`, `npm run check`, `npm test` pass in `frontend/`
- [x] 3.2 Browser check on the local dev server: owner picks a language on `TOURNAMENT`, the bar counts it, Save writes it; `OTHER` shows no language (owner path checked on the local dev server 2026-12-17; the non-owner view is covered by the unit test only)
