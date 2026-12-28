## 1. Backend

- [x] 1.1 `hr_index.sporting_code`: the sporting code of an alpha-2 country
- [x] 1.2 `app/fencingtime_export.py`: rows of the tournament to the bytes of the file
- [x] 1.3 Route `GET /export/fencing-time`, its registry entry
- [x] 1.4 Tests: line, switch, one person in two events, seeding, gender, countries, refusal

## 2. Frontend

- [x] 2.1 The action in the "export everything" card, its hint and refusal in both languages
- [x] 2.2 Test: the action follows the switch and is absent without an individual discipline
- [x] 2.3 A dialog choosing each discipline's weapon, with the server's defaults

## 3. Verification

- [x] 3.1 Code checks and affected tests pass
- [x] 3.2 The generated file has the structure of the files Fencing Time loaded
- [ ] 3.3 Na Duel! 2026 exported and loaded in a licensed Fencing Time
