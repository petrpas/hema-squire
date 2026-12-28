## Context

See proposal.md for motivation. Board freezes a source as rows of `{ref, place, name, club, nationality, hr_id, members}` and replays the organizer's rules over them (`app/board/sources.py`, `standing.py`). A new kind of source only has to produce those rows.

What is known of the format comes from one real file: Fencing Time 4.6.1, one individual event, 42 fencers, pools, a bracket and a third-place bout. The format is undocumented. In that file:

- the root is `FencingTimeData` in the namespace `http://www.fencingtime.com`;
- clubs and fencers stand once for the whole file; an event's `Competitor` points at its fencer through `EventFencer/@id` and at its club through `Club1ID`, `0` meaning none;
- an event's rounds end with one of type `Results`, whose `RoundSeed` elements hold the final places by competitor id (`cid`). The places agree with the bracket and the third-place bout;
- a tied figure is written with a `T` (`21T`), seen in the bracket's seeding;
- the `Results` round reads `Finished` = False although the event is over. The rounds before it read True.

## Goals / Non-Goals

**Goals:**
- Read the places Fencing Time computed, never recompute them.
- Keep everything after the rows (replay, publication, print, export) untouched.

**Non-Goals:**
- Storing the uploaded file, or anything in it beyond the standing.
- Supporting formats of Fencing Time older than `.ftx4`.

## Decisions

**D1. A reader of its own, not a table.** `app/board/fencingtime.py` is a pure function from bytes to events with their rows. Turning the file into a table and passing it through column recognition would ask the organizer to confirm roles the file already states.

**D2. Places come from the `Results` round.** Deriving them from the bracket would duplicate Fencing Time's rules on ties, exclusions and repechage. A place is the leading number of the text, so `3T` is 3 and two of them share. A text without a leading number leaves the row unplaced, for the organizer to settle.

**D3. An event is loadable when** it is individual, has a `Results` round with entries, and every round before it is finished. `Finished` on the `Results` round itself is ignored, as it reads False on a finished event. The other events are still listed, with the reason they cannot be chosen: an organizer who misses their event learns why.

**D4. Two requests, the file sent twice,** as the table does it: a preview that stores nothing, then a load naming the event. The event is named by its `guid`, not its position, so a different file sent with the load is refused rather than read wrongly. The routes are `POST /board/fencing-time/preview` and `POST /board/{discipline}/fencing-time`.

**D5. `defusedxml`.** The file is an upload. The library refuses entity declarations, and the existing 5 MB cap bounds the rest; the sample is 0.34 MB. The standard parser would rely on the version of expat the server carries.

**D6. Sporting codes join `country_code`'s aliases.** They are consulted only after ISO finds nothing, so no reading changes. A table with a column of GER and SUI gains from it as well. The row stores the alpha-2 code where a country is read and the text as written where none is.

**D7. The kind is `fencing_time`,** its label the file's name and the event's. `roles` keeps the event's guid and name, the way a table keeps its sheet.

**D8. No HEMA Ratings ID.** The sample carries none, and its `FIEID` is a different register. The organizer binds people on Osoby as for a table without IDs.

## Risks / Trade-offs

- [One sample, undocumented format] → The reader asks only for the elements it uses and refuses a file missing them by name. It never fails on an element it does not know.
- [Ties in the `Results` round are assumed to be written as in the seeding] → D2 reads the number in either spelling. A second file with a shared third place would settle it.
- [An event without a name: the sample's is empty] → The event is listed by weapon, gender, start and number of fencers.
- [The real sample holds real people] → Tests use the file with invented names, `tmp/fencing-time-test/ftx4-01-kontrola.ftx4`; the original is never committed.
