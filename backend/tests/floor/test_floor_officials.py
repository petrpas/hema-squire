"""Officials on blocks (spec floor-officials), through the API."""

from tests.floor.test_floor_checkin import desk
from tests.floor.test_floor_plan import choose, publish, ready, variants
from tests.floor.test_floor_setup import BASE, fmt, ok, put, scope, serving


def planned(client, auth_headers) -> tuple[dict, dict]:
    """`ready`, with "Plánovat rozhodčí" on."""
    organizer, ids = ready(client, auth_headers)
    scope(client, organizer, plan_officials=True)
    return organizer, ids


def staffed(client, auth_headers, names: list[str], *, referees: int = 1, main: bool = True):
    """Ten Longsword fencers on a published plan, with these referees."""
    organizer, ids = planned(client, auth_headers)
    officials = [official(n, ids, main=main) for n in names]
    ok(
        put(
            client,
            organizer,
            "formats",
            [
                fmt(ids["LS"], pool_min=5, pool_max=5, referees_pool=referees),
                fmt(ids["SB"], pool_min=5, pool_max=5, referees_pool=referees),
            ],
        )
    )
    ok(put(client, organizer, "officials", officials))
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    return organizer, ids


def official(name: str, ids: dict, *, main: bool = True, **extra) -> dict:
    return {
        "name": name,
        "serves": serving(ids["LS"], ids["SB"], main=main),
        "days": ["2099-12-05"],
        **extra,
    }


def assignments(client, headers) -> dict:
    response = client.get(f"{BASE}/officials", headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def seats(body: dict) -> list[dict]:
    return [seat | {"block": block} for block in body["blocks"] for seat in block["seats"]]


def test_publishing_assigns_every_block(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    names = ["Eva", "Filip", "Gita", "Hana"]
    ok(put(client, organizer, "officials", [official(n, ids) for n in names]))
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))

    body = assignments(client, organizer)

    assert body["published"] is True
    assert body["blocks"] and all(s["name"] in names for s in seats(body))


def test_an_official_who_fences_is_kept_off_their_discipline(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    scope(client, organizer, plan_officials=True, fencing_referees=True)
    fencer = desk(client, organizer)["persons"][0]["key"]
    ok(
        put(
            client,
            organizer,
            "officials",
            [official("Jan", ids, person_key=fencer), official("Eva", ids)],
        )
    )
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))

    names = {
        s["name"]
        for s in seats(assignments(client, organizer))
        if s["block"]["discipline_id"] == ids["LS"]
    }

    assert "Jan" not in names


def test_an_unfillable_place_is_stated_and_badged(client, auth_headers):
    organizer, ids = staffed(client, auth_headers, ["Eva", "Filip"], referees=2)
    # Filip drops out after publication
    ok(put(client, organizer, "officials", [official("Eva", ids)]))
    ok(client.post(f"{BASE}/officials/run", headers=organizer))

    body = assignments(client, organizer)
    summary = client.get(f"{BASE}/summary", headers=organizer).json()

    # one referee for two places a pool: every second place stays empty, stated
    second = [s for s in seats(body) if s["slot"] == 1]
    assert second and all(s["official_id"] is None for s in second)
    assert summary["badges"]["plan"] is True


def test_without_a_main_referee_no_variant_is_offered(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    ok(put(client, organizer, "officials", [official("Petr", ids, main=False)]))

    found = variants(client, organizer)

    assert found["variants"] == []
    assert found["infeasible"]["reason"] == "rule"
    assert found["infeasible"]["subject"] == "officials"


def test_a_side_referee_cannot_be_swapped_into_the_main_place(client, auth_headers):
    organizer, ids = staffed(client, auth_headers, ["Eva", "Filip"], referees=2)
    ok(
        put(
            client,
            organizer,
            "officials",
            [official("Eva", ids), official("Filip", ids, main=False)],
        )
    )
    ok(client.post(f"{BASE}/officials/run", headers=organizer))
    body = assignments(client, organizer)
    main = next(s for s in seats(body) if s["slot"] == 0 and s["name"] == "Eva")
    side = next(s for s in seats(body) if s["slot"] == 1 and s["name"] == "Filip")

    response = client.post(
        f"{BASE}/officials/swap", headers=organizer, json={"a": main["id"], "b": side["id"]}
    )

    assert response.status_code == 409, response.text
    assert response.json()["detail"] == "not_main"


def test_no_officials_no_assignment(client, auth_headers):
    organizer, ids = ready(client, auth_headers)
    ok(put(client, organizer, "officials", [official("Eva", ids)]))
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))

    body = assignments(client, organizer)

    assert (body["published"], body["blocks"]) == (False, [])


def test_a_pin_survives_a_rerun_and_a_swap_names_the_broken_rule(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    ok(
        put(
            client,
            organizer,
            "officials",
            [
                official("Eva", ids),
                official("Filip", ids),
                official("Gita", ids, serves=serving(ids["SB"])),
            ],
        )
    )
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    eva = next(
        o["id"]
        for o in client.get(f"{BASE}/setup", headers=organizer).json()["officials"]
        if o["name"] == "Eva"
    )
    first = seats(assignments(client, organizer))[0]

    ok(
        client.put(
            f"{BASE}/officials/seats/{first['id']}",
            json={"official_id": eva, "pinned": True},
            headers=organizer,
        )
    )
    ok(client.post(f"{BASE}/officials/run", headers=organizer))
    again = next(
        s
        for s in seats(assignments(client, organizer))
        if s["block"]["key"] == first["block"]["key"] and s["role"] == first["role"]
    )
    gita = next(
        o["id"]
        for o in client.get(f"{BASE}/setup", headers=organizer).json()["officials"]
        if o["name"] == "Gita"
    )
    refused = client.put(
        f"{BASE}/officials/seats/{again['id']}",
        json={"official_id": gita, "pinned": False},
        headers=organizer,
    )

    assert (again["name"], again["pinned"]) == ("Eva", True)
    assert refused.status_code == 409
    assert refused.json()["detail"] == "not_qualified"


def test_an_officials_rozpis_prints(client, auth_headers):
    organizer, _ = staffed(client, auth_headers, ["Eva"])
    eva = client.get(f"{BASE}/setup", headers=organizer).json()["officials"][0]["id"]

    response = client.get(f"{BASE}/officials/print/official/{eva}", headers=organizer)

    assert response.status_code == 200, response.text
    assert response.content.startswith(b"%PDF")


def test_a_variant_states_the_referees_it_was_fitted_to(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    officials = [
        official("Eva", ids),
        official("Filip", ids, main=False),
        official("Gita", ids, main=False),
    ]
    ok(put(client, organizer, "officials", officials))

    (first, *_) = variants(client, organizer)["variants"]

    assert first["metrics"]["referees"] == [{"day": "2099-12-05", "available": 3, "main": 1}]


def test_the_published_plan_seats_are_the_assignment(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    names = ["Eva", "Filip", "Gita", "Hana"]
    ok(put(client, organizer, "officials", [official(n, ids) for n in names]))
    (first, *_) = variants(client, organizer)["variants"]
    seated = {s["name"] for s in first["metrics"]["seated"]}
    choose(client, organizer, first["key"])
    ok(publish(client, organizer))

    body = assignments(client, organizer)

    assert {s["name"] for s in seats(body)} == seated
    assert all(not b["lost"] for b in body["blocks"])


def test_a_planned_seat_lost_is_refilled_and_stated(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    names = ["Eva", "Filip", "Gita", "Hana"]
    ok(put(client, organizer, "officials", [official(n, ids) for n in names]))
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))
    first = next(
        s for s in seats(assignments(client, organizer)) if s["block"]["discipline_id"] == ids["LS"]
    )
    gone = first["name"]
    rows = client.get(f"{BASE}/setup", headers=organizer).json()["officials"]
    # after publication, the official serves Sabre only
    ok(
        put(
            client,
            organizer,
            "officials",
            [
                official(o["name"], ids, id=o["id"])
                | ({"serves": serving(ids["SB"])} if o["name"] == gone else {})
                for o in rows
            ],
        )
    )
    ok(client.post(f"{BASE}/officials/run", headers=organizer))

    body = assignments(client, organizer)
    longsword = [s for s in seats(body) if s["block"]["discipline_id"] == ids["LS"]]
    lost = [x for b in body["blocks"] for x in b["lost"]]

    assert gone not in {s["name"] for s in longsword}
    assert lost and {x["name"] for x in lost} == {gone}
    assert {x["rule"] for x in lost} == {"not_qualified"}


def test_setup_keeps_the_finals_marks_and_refuses_finals_with_reserve(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    pistes = client.get(f"{BASE}/setup", headers=organizer).json()["pistes"]
    ok(
        put(
            client,
            organizer,
            "pistes",
            [{"id": p["id"], "name": p["name"], "finals": i == 1} for i, p in enumerate(pistes)],
        )
    )
    finals = [{"discipline_id": ids["LS"], "reserve": False, "main": True, "finals": True}]
    ok(put(client, organizer, "officials", [official("Eva", ids, serves=finals)]))
    both = [{"discipline_id": ids["LS"], "reserve": True, "main": True, "finals": True}]
    refused = put(client, organizer, "officials", [official("Eva", ids, serves=both)])

    body = client.get(f"{BASE}/setup", headers=organizer).json()

    assert [p["finals"] for p in body["pistes"]] == [i == 1 for i in range(len(pistes))]
    assert body["officials"][0]["serves"] == finals
    assert refused.status_code == 422
    assert "finals_reserve" in refused.text


def test_the_final_sits_on_the_finals_piste_with_the_finals_referee(client, auth_headers):
    organizer, ids = planned(client, auth_headers)
    pistes = client.get(f"{BASE}/setup", headers=organizer).json()["pistes"]
    finals_piste = pistes[1]["id"]
    ok(
        put(
            client,
            organizer,
            "pistes",
            [{"id": p["id"], "name": p["name"], "finals": p["id"] == finals_piste} for p in pistes],
        )
    )
    eva = [{"discipline_id": ids["LS"], "reserve": False, "finals": True}]
    names = ["Filip", "Gita", "Hana"]
    ok(
        put(
            client,
            organizer,
            "officials",
            [official(n, ids) for n in names] + [official("Eva", ids, serves=eva)],
        )
    )
    (first, *_) = variants(client, organizer)["variants"]
    choose(client, organizer, first["key"])
    ok(publish(client, organizer))

    finals = [a for a in first["activities"] if a["final"]]
    blocks = [
        b
        for b in assignments(client, organizer)["blocks"]
        if set(b["activities"]) & {a["id"] for a in finals}
    ]

    assert finals and {a["piste_id"] for a in finals} == {finals_piste}
    assert blocks and all(any(s["name"] == "Eva" for s in b["seats"]) for b in blocks)
    assert any(r["name"] == "Eva" for r in first["metrics"]["finals_rest"])


def test_without_fencing_referees_a_linked_official_is_not_kept_off(client, auth_headers):
    """Spec floor-setup, Officials and their availability: with "Šermující
    rozhodčí" off no link is read, and the stored link is kept."""
    organizer, ids = planned(client, auth_headers)
    person = desk(client, organizer)["persons"][0]
    fencer = person["key"]
    ok(put(client, organizer, "officials", [official("Jan", ids, person_key=fencer)]))
    choose(client, organizer, variants(client, organizer)["variants"][0]["key"])
    ok(publish(client, organizer))

    longsword = {
        s["name"]
        for s in seats(assignments(client, organizer))
        if s["block"]["discipline_id"] == ids["LS"]
    }
    stored = client.get(f"{BASE}/setup", headers=organizer).json()["officials"]

    # the only referee, and the one Longsword entrant he is linked to
    assert longsword == {person["name"]}
    assert stored[0]["person_key"] == fencer


def test_main_is_judged_per_discipline(client, auth_headers):
    """Spec floor-officials, The main place takes a main referee: main in
    Sabre leads no Longsword piste."""
    organizer, ids = planned(client, auth_headers)
    serves = serving(ids["LS"], main=False) + serving(ids["SB"])
    ok(put(client, organizer, "officials", [official("Petr", ids, serves=serves)]))

    found = variants(client, organizer)

    assert found["variants"] == []
    assert found["infeasible"]["subject"] == "officials"
