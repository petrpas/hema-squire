"""Floor Setup (spec floor-setup), one test per scenario, through the API."""

from sqlalchemy import select

from app.floor import setup as floor_setup
from app.floor.adapters.office import setup_facts
from app.floor.models import FloorFormat
from app.models import Discipline
from tests.floor.test_floor_roster import db_session, tournament
from tests.test_entrants import register, setup_team_tournament, setup_tournament

BASE = "/api/tournaments/cup/floor"


def read(client, headers) -> dict:
    response = client.get(f"{BASE}/setup", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def put(client, headers, section: str, body):
    return client.put(f"{BASE}/setup/{section}", json=body, headers=headers)


def ok(response) -> None:
    assert response.status_code == 204, response.text


def errors(response) -> set[tuple[str, str]]:
    assert response.status_code == 422, response.text
    return {(e["field"], e["code"]) for e in response.json()["detail"]["errors"]}


def fmt(discipline_id: int, **overrides) -> dict:
    return {
        "discipline_id": discipline_id,
        "pool_min": 5,
        "pool_max": 7,
        "advance": None,
        "third_place": False,
        "slot_pool_bout": 4,
        "slot_elim_bout": 6,
        "pause_between_pools": 5,
        **overrides,
    }


def discipline_ids(client, headers) -> dict[str, int]:
    return {d["slug"]: d["id"] for d in read(client, headers)["disciplines"]}


def scope(client, headers, **ticks) -> None:
    ok(put(client, headers, "scope", {"plan_schedule": True, "multi_day": False, **ticks}))


def serving(*discipline_ids: int, reserve: bool = False, main: bool = True) -> list[dict]:
    return [
        {"discipline_id": d, "reserve": reserve, "main": main, "finals": False}
        for d in discipline_ids
    ]


def piste_ids(client, headers) -> list[int]:
    return [p["id"] for p in read(client, headers)["pistes"]]


def read_skeleton(client, headers) -> dict:
    response = client.get(f"{BASE}/plan/skeleton", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def put_skeleton(client, headers, days: list[dict], k: dict[int, int] | None = None):
    body = {"days": days, "k": k or {}}
    return client.put(f"{BASE}/plan/skeleton", json=body, headers=headers)


def put_days(client, headers, days: list[dict]):
    """Days with their skeletons, as two saves: the frame to floor Setup, then
    the skeleton of each day that carries `segments` to the Plan tab (design
    add-plan-workbench D1). Answers the first refusal, else the last save."""
    frames = [{k: v for k, v in d.items() if k != "segments"} for d in days]
    response = put(client, headers, "days", frames)
    if response.status_code != 204:
        return response
    skeletons = [{"date": d["date"], "segments": d["segments"]} for d in days if "segments" in d]
    return put_skeleton(client, headers, skeletons) if skeletons else response


def pistes_and_default_day(client, headers, count: int = 4) -> None:
    """`count` pistes, then the offered day with its offered default skeleton
    (spec floor-day-skeleton, A day's default skeleton follows its frame)."""
    ok(put(client, headers, "pistes", [{"name": str(n)} for n in range(1, count + 1)]))
    ok(put(client, headers, "days", read(client, headers)["days"]["days"]))
    offered = read_skeleton(client, headers)["days"]
    ok(
        put_skeleton(
            client, headers, [{"date": d["date"], "segments": d["segments"]} for d in offered]
        )
    )


def segment(name: str, *lanes: dict, **rest) -> dict:
    return {"name": name, "lanes": list(lanes), **rest}


def lane(pistes: list[int], listed: list[tuple[int, str]], *, reserve=(), name=None) -> dict:
    return {
        "name": name,
        "pistes": [{"piste_id": p} for p in pistes]
        + [{"piste_id": p, "reserve": True} for p in reserve],
        "items": [{"discipline_id": d, "item": item} for d, item in listed],
    }


def every(*discipline_ids: int) -> list[tuple[int, str]]:
    return [(d, item) for d in discipline_ids for item in ("pools", "elim", "finals")]


def summary_missing(client, headers) -> list[str]:
    return client.get(f"{BASE}/summary", headers=headers).json()["setup_missing"]


def day(when: str = "2099-12-05", start: str = "09:00", end: str = "19:00", **rest) -> dict:
    return {"date": when, "start": start, "end": end, **rest}


# ------------------------------------------------------------ days and the skeleton


SEVEN = [
    # the fixtures field at most 40 persons (spec floor-day-skeleton, Weapon check)
    ("Kontrola zbraní a registrace", 45, None, None),
    ("Zahájení turnaje", 30, None, None),
    ("Skupiny", None, None, None),
    ("Oběd", 60, "11:00", "16:00"),
    ("Eliminace a finále", None, None, None),
    ("Vyhlášení", 30, None, None),
    ("Závěr turnaje", 30, None, None),
]


def shape(segments: list[dict]) -> list[tuple]:
    return [(s["name"], s["fixed"], s["window_start"], s["window_end"]) for s in segments]


def listed_in(segment: dict) -> set[tuple[int, str]]:
    return {(i["discipline_id"], i["item"]) for lane in segment["lanes"] for i in lane["items"]}


def test_the_default_day(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": "A"}, {"name": "B"}]))
    pistes = piste_ids(client, organizer)

    days = read(client, organizer)["days"]

    # Setup offers the frame only
    assert days == {
        "stored": False,
        "days": [{"date": "2099-12-05", "start": "09:00", "end": "19:00"}],
    }
    # the Plan tab offers the seven segments
    skeleton = read_skeleton(client, organizer)
    assert skeleton["stored"] is False
    (offered,) = skeleton["days"]
    assert shape(offered["segments"]) == SEVEN
    pools, elim = offered["segments"][2], offered["segments"][4]
    assert listed_in(pools) == {(ids["LS"], "pools"), (ids["SB"], "pools")}
    assert listed_in(elim) == {(d, i) for d in (ids["LS"], ids["SB"]) for i in ("elim", "finals")}
    for fencing in (pools, elim):
        (whole,) = fencing["lanes"]
        assert [p["piste_id"] for p in whole["pistes"]] == pistes
        assert not any(p["reserve"] for p in whole["pistes"])
    assert offered["segments"][0]["lanes"] == []


def test_several_days_start_from_the_first(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    scope(client, organizer, multi_day=True)
    ok(put(client, organizer, "pistes", [{"name": "A"}]))
    ok(put(client, organizer, "days", [day(), day("2099-12-06")]))

    saturday, sunday = read_skeleton(client, organizer)["days"]

    assert shape(saturday["segments"]) == shape(sunday["segments"]) == SEVEN
    assert listed_in(saturday["segments"][2]) and listed_in(saturday["segments"][4])
    assert not any(listed_in(s) for s in sunday["segments"])
    # Sunday's fencing segments carry the pistes with nothing ticked
    assert sunday["segments"][2]["lanes"][0]["pistes"]


def test_a_stored_skeleton_is_kept_beside_a_default(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    scope(client, organizer, multi_day=True)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": "A"}]))
    (a,) = piste_ids(client, organizer)
    saturday = day(segments=[segment("Turnaj", lane([a], every(ids["LS"], ids["SB"])))])
    ok(put_days(client, organizer, [saturday, day("2099-12-06")]))

    skeleton = read_skeleton(client, organizer)

    assert skeleton["stored"] is True
    stored, offered = skeleton["days"]
    assert (stored["stored"], [s["name"] for s in stored["segments"]]) == (True, ["Turnaj"])
    assert (offered["stored"], shape(offered["segments"])) == (False, SEVEN)
    assert not any(listed_in(s) for s in offered["segments"])


def test_saving_days_keeps_a_skeleton(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    pistes_and_default_day(client, organizer)
    (before,) = read_skeleton(client, organizer)["days"]

    ok(put(client, organizer, "days", [day(end="20:00")]))

    (after,) = read_skeleton(client, organizer)["days"]
    assert after["end"] == "20:00"
    assert after["segments"] == before["segments"]


def test_a_frame_leaving_a_window_outside_is_refused(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    pistes_and_default_day(client, organizer)

    response = put(client, organizer, "days", [day(start="09:00", end="15:00")])

    assert response.status_code == 422
    (error,) = response.json()["detail"]["errors"]
    assert (error["field"], error["code"], error["segment"]) == (
        "0.end",
        "window_outside_day",
        "Oběd",
    )
    (still,) = read(client, organizer)["days"]["days"]
    assert still["end"] == "19:00"


def test_a_window_outside_the_day_is_refused(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ok(put(client, organizer, "days", [day(end="18:00")]))

    response = put_skeleton(
        client,
        organizer,
        [
            {
                "date": "2099-12-05",
                "segments": [segment("Oběd", fixed=30, window_start="18:30", window_end="19:00")],
            }
        ],
    )

    assert errors(response) == {("0.segments.0.window_start", "window_outside_day")}
    assert read_skeleton(client, organizer)["stored"] is False


def test_a_backwards_day_is_refused(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    scope(client, organizer, multi_day=True)

    response = put(client, organizer, "days", [day(), day("2099-12-06", "18:00", "09:00")])

    assert errors(response) == {("1.end", "end_not_after_start")}


def test_lengths_are_refused(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": "A"}]))
    (a,) = piste_ids(client, organizer)

    response = put_days(
        client,
        organizer,
        [
            day(
                segments=[
                    segment("A", fixed=60, min=30),
                    segment("B", min=120, max=60),
                    segment("Oběd"),
                    segment("C", fixed=90, window_start="11:00", window_end="12:00"),
                    # pistes and nothing ticked: a fencing segment, no length asked
                    segment("Skupiny", lane([a], [])),
                ]
            ),
        ],
    )

    assert errors(response) == {
        ("0.segments.0.fixed", "fixed_and_range"),
        ("0.segments.1.max", "min_above_max"),
        ("0.segments.2.fixed", "length_required"),
        ("0.segments.3.window_end", "window_too_short"),
    }


def test_a_skeleton_for_an_unknown_day_is_refused(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ok(put(client, organizer, "days", [day()]))

    response = put_skeleton(
        client, organizer, [{"date": "2099-12-09", "segments": [segment("Oběd", fixed=30)]}]
    )

    assert errors(response) == {("0.date", "unknown_day")}


def test_lanes_are_refused_where_they_overlap_or_lack_a_piste(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": n} for n in "ABCD"]))
    a, b, c, d = piste_ids(client, organizer)

    response = put_days(
        client,
        organizer,
        [
            day(
                segments=[
                    segment(
                        "Eliminace",
                        lane([a, b], every(ids["SB"]), name="Šavle"),
                        lane([b, c], every(ids["LS"]), name="Dlouhý meč"),
                    ),
                    segment("Jedna", lane([d], every(ids["SB"]), name="Sama")),
                    segment("Bez planše", lane([], every(ids["LS"]), reserve=[d])),
                    segment("Neznámá", lane([999], [(ids["LS"], "pools"), (12345, "elim")])),
                ]
            )
        ],
    )

    assert errors(response) == {
        ("0.segments.0.lanes.1.pistes.0", "shared_piste"),
        ("0.segments.1.lanes.0.name", "single_lane"),
        ("0.segments.2.lanes.0.pistes", "no_piste"),
        ("0.segments.3.lanes.0.pistes.0", "unknown_piste"),
        ("0.segments.3.lanes.0.items.1", "unknown_discipline"),
    }


def test_a_discipline_over_two_days(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    scope(client, organizer, multi_day=True)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": "A"}]))
    (a,) = piste_ids(client, organizer)
    sb = ids["SB"]

    ok(
        put_days(
            client,
            organizer,
            [
                day(
                    segments=[
                        segment(
                            "Sobota", lane([a], every(ids["LS"]) + [(sb, "pools"), (sb, "elim")])
                        )
                    ]
                ),
                day("2099-12-06", segments=[segment("Finále", lane([a], [(sb, "finals")]))]),
            ],
        )
    )

    saturday, sunday = read_skeleton(client, organizer)["days"]
    assert [s["name"] for s in saturday["segments"]] == ["Sobota"]
    assert sunday["segments"][0]["lanes"][0]["items"] == [{"discipline_id": sb, "item": "finals"}]
    missing = summary_missing(client, organizer)
    assert not [m for m in missing if m.startswith(("item:", "order:"))]


def test_a_segment_keeps_its_id_across_saves(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    pistes_and_default_day(client, organizer)
    (stored,) = read_skeleton(client, organizer)["days"]
    pools = stored["segments"][2]

    renamed = [segment("Zahájení", fixed=30), {**pools, "name": "Šerm"}]
    ok(put_skeleton(client, organizer, [{"date": stored["date"], "segments": renamed}]))

    (again,) = read_skeleton(client, organizer)["days"]
    assert [s["name"] for s in again["segments"]] == ["Zahájení", "Šerm"]
    assert again["segments"][1]["id"] == pools["id"]
    assert again["segments"][0]["lanes"] == []


def test_an_item_never_listed_is_incomplete(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": "A"}]))
    (a,) = piste_ids(client, organizer)
    listed = [x for x in every(ids["LS"], ids["SB"]) if x != (ids["SB"], "finals")]

    ok(put_days(client, organizer, [day(segments=[segment("Turnaj", lane([a], listed))])]))

    missing = summary_missing(client, organizer)
    assert f"item:{ids['SB']}:finals" in missing
    assert f"item:{ids['LS']}:finals" not in missing


def test_an_elimination_before_its_pools_is_incomplete(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": "A"}]))
    (a,) = piste_ids(client, organizer)
    sb = ids["SB"]

    ok(
        put_days(
            client,
            organizer,
            [
                day(
                    segments=[
                        segment("Ráno", lane([a], every(ids["LS"]) + [(sb, "elim")])),
                        segment("Odpoledne", lane([a], [(sb, "pools"), (sb, "finals")])),
                    ]
                )
            ],
        )
    )

    assert f"order:{sb}:elim" in summary_missing(client, organizer)


def test_one_day_is_one_day(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)

    second = put(client, organizer, "days", [day(), day("2099-12-06")])

    assert errors(second) == {("days", "single_day")}


# ------------------------------------------------------------ scope


def test_two_days_cannot_become_one_by_a_tick(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    scope(client, organizer, multi_day=True)
    ok(put(client, organizer, "days", [day(), day("2099-12-06")]))

    response = put(client, organizer, "scope", {"plan_schedule": True, "multi_day": False})

    assert errors(response) == {("multi_day", "several_days")}


def test_officials_need_the_schedule(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)

    response = put(client, organizer, "scope", {"plan_schedule": False, "plan_officials": True})

    assert errors(response) == {("plan_officials", "needs_schedule")}
    assert read(client, organizer)["scope"] == {
        "plan_schedule": True,
        "multi_day": False,
        "fencing_referees": False,
        "plan_officials": False,
    }


def test_no_schedule_asks_only_for_formats(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    assert "days" in summary_missing(client, organizer)

    ok(put(client, organizer, "scope", {"plan_schedule": False}))

    assert sorted(summary_missing(client, organizer)) == sorted(
        [f"format:{ids['LS']}", f"format:{ids['SB']}"]
    )


def test_officials_hidden_not_deleted(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    scope(client, organizer, plan_officials=True)
    ok(put(client, organizer, "officials", [official(f"R{n}") for n in range(6)]))

    scope(client, organizer, plan_officials=False)
    scope(client, organizer, plan_officials=True)

    assert [o["name"] for o in read(client, organizer)["officials"]] == [f"R{n}" for n in range(6)]


# ------------------------------------------------------------ pistes


def test_setup_shows_no_piste_use_and_refuses_removing_a_used_one(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": n} for n in "ABCDEF"]))
    a, b, c, d, e, f = piste_ids(client, organizer)
    ok(
        put_days(
            client,
            organizer,
            [
                day(
                    segments=[
                        segment(
                            "Eliminace",
                            lane([a, b, c, d], every(ids["SB"]), name="Šavle"),
                            lane([e], [(ids["LS"], "pools")], name="Dlouhý meč"),
                        ),
                        segment("Eliminace LS", lane([a, b], every(ids["LS"]), reserve=[e])),
                    ]
                )
            ],
        )
    )

    # waterfall: Setup states what the organizer set, not what the plan uses
    assert {tuple(p) for p in read(client, organizer)["pistes"]} == {("id", "name", "finals")}
    refused = put(
        client,
        organizer,
        "pistes",
        [{"id": x, "name": n} for x, n in zip((a, b, c, d, f), "ABCDF", strict=True)],
    )
    assert refused.status_code == 422
    (error,) = refused.json()["detail"]["errors"]
    assert (error["code"], error["piste"]) == ("in_use", "E")
    assert error["segments"] == ["Eliminace", "Eliminace LS"]


def test_piste_names_are_unique_and_may_swap(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": "A"}, {"name": "B"}]))
    a, b = read(client, organizer)["pistes"]

    refused = put(client, organizer, "pistes", [{"name": "A"}, {"name": "a"}])
    assert errors(refused) == {("1.name", "duplicate")}

    swapped = [{"id": a["id"], "name": "B"}, {"id": b["id"], "name": "A"}]
    ok(put(client, organizer, "pistes", swapped))
    assert [(p["id"], p["name"]) for p in read(client, organizer)["pistes"]] == [
        (a["id"], "B"),
        (b["id"], "A"),
    ]


# ------------------------------------------------------------ formats


def test_the_advancing_count_is_always_stated(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)

    unsaved = read(client, organizer)["formats"][0]
    assert (unsaved["stored"], unsaved["advance"], unsaved["missing"]) == (False, None, ["format"])
    assert (unsaved["third_place"], unsaved["pause_between_pools"]) == (True, 10)
    assert (unsaved["referees_pool"], unsaved["referees_elim"]) == (1, 1)

    ok(put(client, organizer, "formats", [fmt(ids["LS"])]))

    session = db_session()
    row = session.scalars(select(FloorFormat).where(FloorFormat.discipline_id == ids["LS"])).one()
    # NULL is "all", and it is what the saved format states
    assert row.advance is None


def test_a_new_formats_elimination_bout_is_seven_minutes(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)

    unsaved = {f["discipline_id"]: f for f in read(client, organizer)["formats"]}[ids["LS"]]
    assert unsaved["stored"] is False
    assert (unsaved["slot_elim_bout"], unsaved["slot_pool_bout"]) == (7, 4)
    assert unsaved["pause_between_pools"] == 10

    # a format saved at 6 keeps it: the default is a never-saved format's only
    ok(put(client, organizer, "formats", [fmt(ids["LS"], slot_elim_bout=6)]))

    saved = {f["discipline_id"]: f for f in read(client, organizer)["formats"]}[ids["LS"]]
    assert (saved["stored"], saved["slot_elim_bout"]) == (True, 6)


def test_referees_differ_by_stage(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)

    ok(put(client, organizer, "formats", [fmt(ids["SB"], referees_pool=1, referees_elim=2)]))

    formats = {f["discipline_id"]: f for f in read(client, organizer)["formats"]}
    assert (formats[ids["SB"]]["referees_pool"], formats[ids["SB"]]["referees_elim"]) == (1, 2)
    assert formats[ids["SB"]]["missing"] == []


def test_a_format_is_refused_field_by_field(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)

    response = put(
        client, organizer, "formats", [fmt(ids["LS"], pool_min=8, pool_max=6, points_team_bout=5)]
    )

    assert errors(response) == {
        ("0.pool_min", "above_max"),
        ("0.points_team_bout", "individual_discipline"),
    }
    too_large = put(
        client, organizer, "formats", [fmt(ids["LS"], pool_max=11, advance=1, referees_pool=0)]
    )
    assert response.status_code == too_large.status_code == 422
    assert {e["field"] for e in too_large.json()["detail"]["errors"]} == {
        "0.pool_max",
        "0.advance",
        "0.referees_pool",
    }
    many = put(client, organizer, "formats", [fmt(ids["LS"], advance=129)])
    (error,) = many.json()["detail"]["errors"]
    assert (error["field"], error["code"]) == ("0.advance", "out_of_range")
    assert error["params"]["max"] == 128
    ok(put(client, organizer, "formats", [fmt(ids["LS"], advance=128)]))


def test_a_team_disciplines_format_names_both_stages(client, auth_headers):
    organizer = auth_headers()
    setup_team_tournament(client, organizer)
    ids = discipline_ids(client, organizer)

    (team,) = read(client, organizer)["formats"]
    assert team["slot_team_match"] == 25

    missing = put(client, organizer, "formats", [fmt(ids["TM"], points_elim=10)])
    assert errors(missing) == {
        ("0.slot_team_match", "required"),
        ("0.points_elim", "team_discipline"),
    }
    ok(put(client, organizer, "formats", [fmt(ids["TM"], slot_team_match=30, points_team_bout=5)]))
    (team,) = read(client, organizer)["formats"]
    assert (team["stored"], team["slot_team_match"], team["points_team_bout"]) == (True, 30, 5)


def _second_longsword(client, organizer) -> None:
    response = client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "LSW", "name": "Longsword W", "weapon": "ls", "capacity": 10, "fee": 800},
        headers=organizer,
    )
    assert response.status_code in (200, 201), response.text


def test_only_the_same_weapon_is_taken_over(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    _second_longsword(client, organizer)
    ids = discipline_ids(client, organizer)

    other = put(client, organizer, "formats", [fmt(ids["LSW"], takes_pools_from=ids["SB"])])
    assert errors(other) == {("0.takes_pools_from", "other_weapon")}

    ok(put(client, organizer, "formats", [fmt(ids["LSW"], takes_pools_from=ids["LS"])]))
    formats = {f["discipline_id"]: f for f in read(client, organizer)["formats"]}
    assert formats[ids["LSW"]]["takes_pools_from"] == ids["LS"]

    chain = put(client, organizer, "formats", [fmt(ids["LS"], takes_pools_from=ids["LSW"])])
    assert errors(chain) == {("0.takes_pools_from", "source_takes_over")}


def test_a_target_listed_before_its_source_is_incomplete(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    _second_longsword(client, organizer)
    scope(client, organizer, multi_day=True)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "pistes", [{"name": "A"}]))
    (a,) = piste_ids(client, organizer)
    lsw = ids["LSW"]
    ok(put(client, organizer, "formats", [fmt(lsw, takes_pools_from=ids["LS"])]))

    ok(
        put_days(
            client,
            organizer,
            [
                day(
                    segments=[
                        segment(
                            "Sobota", lane([a], every(ids["SB"]) + [(lsw, "elim"), (lsw, "finals")])
                        )
                    ]
                ),
                day("2099-12-06", segments=[segment("Neděle", lane([a], every(ids["LS"])))]),
            ],
        )
    )

    missing = summary_missing(client, organizer)
    assert f"order:{lsw}:elim" in missing
    # a target has no pools to list
    assert f"item:{lsw}:pools" not in missing


def test_a_slug_edit_keeps_the_format(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "formats", [fmt(ids["LS"], pool_max=6)]))

    renamed = client.patch(
        "/api/tournaments/cup/disciplines/LS",
        json={"slug": "LSO", "weapon": "LS", "capacity": 10, "fee": 800},
        headers=organizer,
    )
    assert renamed.status_code == 200, renamed.text

    assert discipline_ids(client, organizer)["LSO"] == ids["LS"]
    formats = {f["discipline_id"]: f for f in read(client, organizer)["formats"]}
    assert (formats[ids["LS"]]["stored"], formats[ids["LS"]]["pool_max"]) == (True, 6)


def test_deleting_a_discipline_takes_its_format(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    ok(put(client, organizer, "formats", [fmt(ids["SB"])]))

    deleted = client.delete("/api/tournaments/cup/disciplines/SB", headers=organizer)

    assert deleted.status_code == 204, deleted.text
    session = db_session()
    assert session.get(Discipline, ids["SB"]) is None
    assert session.scalars(select(FloorFormat)).all() == []


# ------------------------------------------------------------ officials


def official(name: str, **overrides) -> dict:
    return {"name": name, "serves": [], "days": [], **overrides}


def test_choosing_the_fencer_names_the_official(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    register(client, auth_headers(email="j@example.com", name="Jan Novák"))
    (person,) = read(client, organizer)["persons"]

    ok(put(client, organizer, "officials", [official("", person_key=person["key"])]))

    (stored,) = read(client, organizer)["officials"]
    assert (stored["name"], stored["person_key"], stored["link_lost"]) == (
        "Jan Novák",
        person["key"],
        False,
    )


def test_a_link_whose_person_left_is_stated(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    jan = auth_headers(email="j@example.com", name="Jan Novák")
    register(client, jan)
    (person,) = read(client, organizer)["persons"]
    ok(
        put(
            client,
            organizer,
            "officials",
            [official("", person_key=person["key"], serves=serving(ids["LS"]))],
        )
    )

    cancelled = client.post("/api/tournaments/cup/my-registration/cancel", headers=jan)
    assert cancelled.status_code == 200, cancelled.text

    (stored,) = read(client, organizer)["officials"]
    assert (stored["name"], stored["serves"], stored["link_lost"]) == (
        "Jan Novák",
        serving(ids["LS"]),
        True,
    )
    # saving the section again keeps the lost link rather than refusing it
    ok(put(client, organizer, "officials", [_input(stored)]))


def _input(out: dict) -> dict:
    return {k: v for k, v in out.items() if k != "link_lost"}


def test_reserve_is_per_discipline(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    both = serving(ids["LS"]) + serving(ids["SB"], reserve=True, main=False)

    ok(put(client, organizer, "officials", [official("Eva", serves=both)]))

    (eva,) = read(client, organizer)["officials"]
    assert eva["serves"] == both


def test_a_new_link_to_nobody_is_refused(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)

    response = put(
        client,
        organizer,
        "officials",
        [official("Petr", person_key="reg:999", serves=serving(999)), official("")],
    )

    assert errors(response) == {
        ("0.person_key", "unknown_person"),
        ("0.serves.0", "unknown_discipline"),
        ("1.name", "required"),
    }


# ------------------------------------------------------------ parameters


def test_rotation_is_kept_while_the_officials_are_off(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    scope(client, organizer, plan_officials=True)
    ok(put(client, organizer, "params", {"rotate_referees": True}))
    assert read(client, organizer)["params"]["rotate_referees"] is True

    scope(client, organizer, plan_officials=False)
    scope(client, organizer, plan_officials=True)

    assert read(client, organizer)["params"]["rotate_referees"] is True


def test_the_planner_reads_rotation_only_with_the_officials(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    scope(client, organizer, plan_officials=True)
    ok(put(client, organizer, "params", {"rotate_referees": True}))

    def rotates() -> bool:
        session = db_session()
        return floor_setup.effective(session, setup_facts(tournament(session))).rotate

    assert rotates() is True
    scope(client, organizer, plan_officials=False)
    assert rotates() is False


def test_parameters_read_their_defaults_and_refuse_unknown_keys(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)

    stored = read(client, organizer)
    assert stored["params"] == {
        "slack_percent": 10,
        "min_rest_minutes": 10,
        "rotate_referees": False,
    }
    assert stored["preferences"] == {
        "pool_size": "larger",
        "club_weight": 10,
        "nationality_weight": 3,
    }
    assert put(client, organizer, "params", {"club_weight": 2}).status_code == 422

    ok(put(client, organizer, "preferences", {"club_weight": 4, "pool_size": "smaller"}))
    assert put(client, organizer, "params", {"finals": "tournament"}).status_code == 422
    assert put(client, organizer, "params", {"slack_percent": 101}).status_code == 422
    ok(put(client, organizer, "params", {"slack_percent": 15}))

    stored = read(client, organizer)
    assert (stored["preferences"]["club_weight"], stored["preferences"]["pool_size"]) == (
        4,
        "smaller",
    )
    # each section keeps the other's keys
    assert stored["params"]["slack_percent"] == 15


def test_fencing_referees_need_the_officials(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)

    response = put(
        client,
        organizer,
        "scope",
        {"plan_schedule": True, "plan_officials": False, "fencing_referees": True},
    )

    assert errors(response) == {("fencing_referees", "needs_officials")}


def test_finals_without_main_is_refused(client, auth_headers):
    organizer = auth_headers()
    setup_tournament(client, organizer)
    ids = discipline_ids(client, organizer)
    serves = [{"discipline_id": ids["LS"], "reserve": False, "main": False, "finals": True}]

    response = put(client, organizer, "officials", [official("Eva", serves=serves)])

    assert errors(response) == {("0.serves.0", "finals_main")}
