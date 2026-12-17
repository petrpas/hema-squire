## Context

`LanguageSection` (added by mail-language-follows-recipient) sits on `OTHER` and PATCHes `language` from the select's `onChange`, then refetches. It registers no saver, so the save bar never sees it, and it reports a refusal with one fixed line ("Jazyk se nepodařilo změnit."). In production the owner read a successful pick as "nothing happened", and on Na Duel! 2026 — published before the account holder became mandatory — every write is refused `setup_incomplete` by `guard_published_completeness`, which the fixed line hides.

The save bar already does everything wanted here: it counts pending changes per tab, flushes each registered saver, and renders a `setup_incomplete` refusal through `saveFailureMessage` as the missing items plus the tab that supplies them.

## Goals / Non-Goals

**Goals:**
- The language is written by `TOURNAMENT`'s save control and by nothing else.
- A non-owner sees the language stated, never a control, and never sends it.
- A refused language save names what is missing and where.

**Non-Goals:**
- No change to `guard_published_completeness`: a legacy-incomplete published tournament stays refused until its missing item is supplied (owner decision 2026-12-17).
- No save bar on `OTHER`.
- No backend change; the owner-only rule stays enforced server-side (mail-language-follows-recipient D5).

## Decisions

**D1 — Its own section with its own saver, not a field of `IdentitySection`.** `LanguageSection` keeps its file and becomes a section registering `useSectionSaver(registry, "tournament", "language", …)`. Folding it into `IdentitySection` would grow a 414-line file and would put an owner-only field into a saver every team member flushes. Two savers on one tab is the existing pattern (`PAYMENTS`). Alternative rejected: one combined PATCH — the bar already reports per saver, and a refusal of the language must not be confused with one of the identity fields.

**D2 — Placed after the titular organizers.** It is not an identity field, so it does not take a place in the identity order `tournament-admin` fixes; last on the tab disturbs nothing above it.

**D3 — Sends `language` only when changed.** The saver's `pendingCount` is 1 only while the local pick differs from `detail.language`; `flush` sends `{ language }` alone. Re-picking the stored value returns the count to 0. A non-owner renders no select, so their saver can never be pending.

**D4 — Non-owner statement.** For a non-owner the section shows the language's name as text with a hint that only the owner changes it. `isOwner` is computed in `SetupPanel` already and passed down.

**D5 — Failure through `saveFailureMessage`.** `flush` catches and returns `saveFailureMessage(err, apiErrors(err), detail, t)` like every other section, so `setup_incomplete` reads "missing: account holder — tab Payments". The section's own `failed` line and the `setup.language.failed` string go.

**D6 — Local state resets on refetch.** As the other sections do, a `useEffect` on `detail` resets the pick to `detail.language`, so after a save the count returns to 0 from the refetched value rather than from an optimistic one.

## Risks / Trade-offs

- [An owner who changes only the language must now press Save] → that is the point: it is how every other setting behaves, and the bar's count makes the pending change visible.
- [Leaving Setup with a picked but unsaved language] → covered by the existing unsaved-changes confirmation, since the saver is registered on a tab.
