## 1. Items follow the reservation mode

- [x] 1.1 `setup.owing_mode` replaces only the deposit mode for items; no window opens before the seating deadline.
- [x] 1.2 The expiry pass ends unpaid reserved items once the deadline has passed.
- [x] 1.3 Mail states the release at the deadline, never the queue.
- [x] 1.4 Setup option texts for an event without disciplines, in Czech and English.
- [x] 1.5 Tests in `tests/test_events.py` and `tests/test_entrants.py`.

## 2. Production data

- [x] 2.1 `scripts/restore_lapsed_items.py`, dry run by default, with a test.
- [ ] 2.2 Deploy, review the dry run, then apply it on the affected event.
