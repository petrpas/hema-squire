## 1. One definition of live

- [x] 1.1 Regression test in `backend/tests/test_entrants.py`: a reservation past its window, before the expiry pass, is listed, counted, and keeps the next fencer in the queue.
- [x] 1.2 `availability.live_registration` reads the reserved state alone.
- [x] 1.3 The two tests that took a passed window for an expiry run the expiry pass first: `test_an_expired_reservation_is_gone` and `test_an_expired_reservation_gives_its_place_back`.
