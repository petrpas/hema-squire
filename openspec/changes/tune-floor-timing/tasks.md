## 1. Elimination gaps (engine)

- [x] 1.1 In `engine/schedule.py` `ready_of`, start round r > 1 no earlier than the last end of round r − 1 plus `(rest + 1) // 2`, or plus the full `rest` for a final template (final and third place); round 1 keeps the full rest after its pools (design D1, D2)
- [x] 1.2 Count the gaps still ahead in each template's `tail`: the half gaps between remaining rounds and the full gap before the finals (design D3)
- [x] 1.3 Engine tests in `tests/floor` with no database: half the rest between rounds, the full rest before the final and the third-place bout, an odd rest rounding up (15 → 8), a bracket of two getting the full rest after its pools, and the 64-on-4 case planning a content of 149 minutes (spec floor-planner scenarios)
- [x] 1.4 Hypothesis property (`--hypothesis-profile=dev`): in every feasible variant, no bout of round r > 1 starts before the previous round's last end plus the half rest, and no final or third-place bout before the full rest; with the rest rule lifted, the gaps are gone
- [x] 1.5 Run the existing schedule, variants, officials and replan tests in `tests/floor`, and fix only tests whose expected times relied on the gapless rounds, stating each one's new figure

## 2. Format default

- [x] 2.1 `setup._default_format` returns `slot_elim_bout=7`; stored formats untouched (design D5)
- [x] 2.2 Setup API test: a never-saved format reads 7 for the elimination bout, 4 for the pool bout and 10 for the pause; a format saved with 6 still reads 6

## 3. Weapon check by headcount

- [x] 3.1 Add a helper in `app.floor.people` returning the set of person keys fencing in given disciplines (entrant keys, a team discipline's members), read through `people.entrants`; let `planning._counts` reuse it for `who` if that stays simple (design D6)
- [x] 3.2 The skeleton endpoint computes the headcount of the day offered with items and passes it through `setup.read_skeleton` to `skeleton.default_day`; other offered days get 0
- [x] 3.3 `skeleton.default_day` fixes "Kontrola zbraní a registrace" at 45 minutes for a headcount of at most 40 and at 60 above, with the constants of design D7; "Zahájení turnaje" stays 30
- [x] 3.4 API tests (spec floor-day-skeleton scenarios): 38 persons → 45, 41 → 60, a person in two disciplines counted once (30 + 15 with 6 shared → 39 → 45), a two-day tournament with 60 persons offering Saturday 60 and Sunday 45, a stored 45 kept after the roster grows to 50

## 4. Minimum rest hint

- [x] 4.1 Replace `floor.setup.params.min_rest_minutesHint` in `cs.json` and `en.json` with the texts of design D8
- [x] 4.2 Frontend test in the Parametry tab: the minimum rest's line names pools to elimination, two disciplines, the finals, and half between elimination rounds

## 5. Checks

- [x] 5.1 Backend from `backend/`: `uv run ruff check .`, `uv run basedpyright`, and `pytest tests/floor -q --maxfail=3 --tb=short --show-capture=no --hypothesis-profile=dev`
- [x] 5.2 Frontend from `frontend/`: `npm run typecheck`, `npm run check`, and the setup and plan tab tests
- [x] 5.3 On ttt-test-2027 in the browser: "Navrhnout varianty" shows the elimination segment longer by the gaps, and the Rozvrh shows a gap between rounds and a longer one before the finals; the Parametry hint reads the new text. Do not publish
  - Checked 2026-11-28: Varianta 1 ends 17:52 against the published 17:30; Team Sabre Open's elimination runs 13:45–15:35 (50 + 5 + 25 + 5 + 25), its finals on piste B from 15:45; the Parametry hint reads the new text; no console errors. Rozvrh not checked: it draws the working version, and choosing the variant as working would change the owner's plan state
