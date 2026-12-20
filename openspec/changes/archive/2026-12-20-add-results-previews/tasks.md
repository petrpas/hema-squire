## 1. Routing

- [x] 1.1 Add the results handle to `deploy/Caddyfile` in front of the tournament-card handle (design D1). Use two matchers, with and without the discipline, sharing the crawler User-Agent list with `@preview` so that the two lists cannot drift. Rewrite to `/api/tournaments/{slug}/results-preview[/{discipline}]?{query}`.
- [x] 1.2 Check the rewrite on a local Caddy (`caddy run` with the deploy Caddyfile and a stub upstream). Confirm that `club=a&club=b`, a percent-encoded `club=%C5%BEd%C3%A1r` and `&v=2` reach the upstream intact, that a browser UA still gets `index.html`, and that `/t/x/entrants/y` still reaches `/preview`.

## 2. Card builder

- [x] 2.1 Expose the helpers `app/resultspreview.py` needs from `app/linkpreview.py`, without changing the tournament card's output: `discord_text`, `card_date`, serialization, component counting, budgets and `NOT_FOUND_DOCUMENT` (design D3).
- [x] 2.2 Write the filter in `app/resultspreview.py`. It folds `club` and `team` values via `nameranking.normalise` and matches them as substrings. On a team discipline, `club` matches the members' and the team's own club and `team` matches the team's name. On an individual discipline `team` keeps nothing. Empty values are ignored (spec `results-previews`, A filter narrows the card to one's own).
- [x] 2.3 Write row selection: the podium (place ≤ 3) together with the filtered rows, in standing order, with `…` gaps between and after, and with the podium only on the tournament card without a filter (design D4).
- [x] 2.4 Format rows: strong place and name for places 1–4, the flag emoji from alpha-2, `rus` for RU, an unreadable nationality as escaped text, and ` · club`. A team row is place and name only (design D5).
- [x] 2.5 Build the payload: heading (tournament, discipline, `Final standings`), one text display per discipline, a subtext filter line, the `As of … at HH:MM ZONE` line, and the `Open results` button without the query. Cut to 3000 bytes and 40 components with `and N more` / `and N more disciplines` (design D6, D7).
- [x] 2.6 Write the not-yet card, which names only the tournament, and the discipline where the slug names one. Build the full document with the Open Graph title and description (spec `results-previews`, The card's frame and its link).

## 3. Endpoint

- [x] 3.1 Add `GET /api/tournaments/{slug}/results-preview` and `…/results-preview/{discipline}` to `routers/link_preview.py`. Read the query's repeated `club` and `team` parameters. Build from `public_results`, so that only what the Výsledky tab shows can reach the card (design D2). Answer 404 with `NOT_FOUND_DOCUMENT` where the tournament is not public, and send the not-yet card with `Cache-Control: no-store` (design D8, D9).

## 4. Tests

- [x] 4.1 In `tests/test_results_preview.py`, write the row-selection scenarios: podium then 14, 15, `…`, 31, `…`; a shared third place; a fencer on the podium listed once; the tournament card without a filter.
- [x] 4.2 Write the filter scenarios: diacritics and case, `team` or `club` on a team discipline, a repeated `club`, a filter keeping nobody still stated, and `v=2` changing nothing.
- [x] 4.3 Write the endpoint scenarios: a draft gives a response byte-identical to an unknown slug; an unpublished and an unknown discipline give the not-yet card with `no-store` and no rows; an unpublished discipline is absent from the tournament card; the button drops the filter.
- [x] 4.4 Write the limit and escaping scenarios: 120 rows are cut to at most 3000 bytes and keep the time line and button; at most 40 components; a club `**Best** club` stays literal; Russia reads `rus` with no emoji; the time line reads `As of 20.12.2026 at 18:30 CET` for 17:30 UTC.
- [x] 4.5 Run `pytest tests/test_results_preview.py tests/test_link_preview.py -q`, `uv run ruff check .` and `uv run basedpyright` from `backend/`.

- [x] 4.6 Add the field size to the `Final standings` line where the card lists one discipline (`42 fencers`, `6 teams`, unfiltered count), the line alone across several; test both and the filter leaving it unchanged.

## 5. Carve-out and rollout

- [x] 5.1 Extend the flag carve-out paragraph in `CLAUDE.md` by name to the Discord results card (flag emoji, Russia as `rus`), matching the `design-system` delta.
- [x] 5.2 After deploy, outside deploy windows: paste an unpublished discipline's link into Discord, publish it, and paste the link again. Record whether `no-store` let Discord crawl afresh. If it did not, apply the `&v=2` sentence fallback (design D8) as a spec delta. Then paste a filtered link and judge whether `rus` reads at about a flag's width; use `ru` if not.
- [x] 5.3 After deploy, paste a card listing places 1 to 10 or more and check that the figure-space padding puts every flag and name in line, that Discord does not strip a line's leading figure space, and how the medal rows sit against the padded ones.
