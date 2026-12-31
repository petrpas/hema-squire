## 1. Teams

- [x] 1.1 Take the format's count for teams in the planner and in `bracket.advance_count` (design D1); verify by an engine test that 18 teams with 16 advancing plan 15 matches and the third place, and by API tests that the ranking, its print, the proposal and the confirmed bracket hold the first 16, that "všichni" still takes all 18, and that the two left out stand 17th and 18th in the final standing
- [x] 1.2 Do the same for a team discipline that takes over; verify by an API test that its page of the source's print has the line under the format's count

## 2. The field

- [x] 2.1 Add the route that sets the count, with its entry in `api_v1/registry.py`, and state how many continue in the pools' answer (design D2, D4); verify by API tests that Setup's formats show the new number, that a new plan is made for it, and that 1, more than continue, and a change after closing are refused
- [x] 2.2 List the disciplines that take over in the source's answer, and let the route set theirs (design D5); verify by API tests that an individual and a team target are listed with the counts the print states, that changing one leaves the source and the other as they are, that its proposal follows, and that it is refused once the source's pools are closed
- [x] 2.3 Add the fields to the panel until the pools are closed (design D3, D6, D7); verify by component tests that it is filled in from the format, that nothing is sent when it is left unchanged, that a refresh keeps the number being typed, that the line moves after saving, that printing straight after typing prints the new count, that a target has its own field named by its discipline, that the confirmation states every count, and that closed pools state the counts as text
- [x] 2.4 Add the texts in Czech and English; verify the locale parity test passes

## 3. Finish

- [x] 3.1 Try it in the running app on a team and an individual discipline, and on one whose pools another takes over: change the count, print, close, confirm; verify by eye that the line, the print and the bracket agree
- [x] 3.2 Run `uv run ruff check .`, `uv run basedpyright` and `pytest tests/floor` from `backend/`; from `frontend/`, `npm run typecheck`, `npm run check` and the floor tests; verify all pass
