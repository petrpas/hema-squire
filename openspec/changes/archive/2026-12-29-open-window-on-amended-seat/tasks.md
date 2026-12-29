## 1. A seat won by an amendment comes with a window

- [x] 1.1 Regression test in `backend/tests/test_reservation_lifecycle.py`: a registration amended into the queue and back to a free seat owes for it under a fresh payment window.
- [x] 1.2 `amendment.apply_amendment` opens the window where the registration was wholly in the queue and now owes for a seat.
