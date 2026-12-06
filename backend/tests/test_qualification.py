"""A discipline's qualification criteria and the feature that puts them in force
(spec qualification-criteria, tournament-features, tournament-admin,
data-export; change add-qualification-criteria).

Within this capability the criteria are a statement: what is tested here is
which lists a discipline may carry, which of them a reader is shown, and that
stating them moves nobody."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import qualification
from app.models import (
    CriterionBound,
    CriterionKind,
    Discipline,
    DisciplineCriterion,
    DisciplineKind,
    OutgoingMail,
    Registration,
    Tournament,
)
from tests.conftest import post_restore, publish, set_features

SLUG = "cup"

RATING_BELOW_1400 = {"kind": "hr_rating", "bound": "short_of", "threshold": 1400}
RATING_AT_LEAST_1400 = {"kind": "hr_rating", "bound": "reaches", "threshold": 1400}
RANK_OUTSIDE_300 = {"kind": "hr_rank", "bound": "short_of", "threshold": 300}
NO_MEDAL = {"kind": "text", "text": "bez medaile na turnaji o 30 a více lidech"}


def make_cup(client, headers, **features: bool) -> None:
    response = client.post(
        "/api/tournaments",
        json={"slug": SLUG, "display_name": "Cup", "date": "2099-12-05"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    set_features(client, headers, SLUG, **features)


def body(**fields) -> dict:
    """A whole discipline save, as the Setup row sends it."""
    return {"weapon": "LS", "capacity": 10, "fee": 800, **fields}


def team_body(**fields) -> dict:
    return body(kind="team", team_min=3, team_max=5, **fields)


def add(client, headers, **fields):
    return client.post(f"/api/tournaments/{SLUG}/disciplines", json=body(**fields), headers=headers)


def patch(client, headers, slug: str, payload: dict):
    return client.patch(
        f"/api/tournaments/{SLUG}/disciplines/{slug}", json=payload, headers=headers
    )


def errors(response) -> list[tuple[str, str]]:
    return [(e["field"], e["code"]) for e in response.json()["detail"]["errors"]]


def stored(engine, slug: str) -> list[tuple]:
    with Session(engine) as session:
        discipline = session.scalars(select(Discipline).where(Discipline.slug == slug)).one()
        return [(c.kind, c.bound, c.threshold, c.text) for c in discipline.criteria]


def console_discipline(client, headers, slug: str) -> dict:
    detail = client.get(f"/api/tournaments/{SLUG}", headers=headers).json()
    return next(d for d in detail["disciplines"] if d["slug"] == slug)


# --- which lists a discipline may carry ---------------------------------------


def test_rating_condition_on_a_team_discipline_is_refused_and_nothing_stored(
    client, auth_headers, engine
):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True, feature_teams=True)
    refused = client.post(
        f"/api/tournaments/{SLUG}/disciplines",
        json=team_body(qualification=[RATING_AT_LEAST_1400]),
        headers=organizer,
    )
    assert refused.status_code == 422
    assert errors(refused) == [("qualification.0", "qualification_needs_rating_category")]
    with Session(engine) as session:
        assert session.scalar(select(func.count()).select_from(Discipline)) == 0
        assert session.scalar(select(func.count()).select_from(DisciplineCriterion)) == 0


def test_free_text_is_accepted_on_a_team_discipline(client, auth_headers, engine):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True, feature_teams=True)
    same_club = {"kind": "text", "text": "všichni členové z jednoho klubu"}
    created = client.post(
        f"/api/tournaments/{SLUG}/disciplines",
        json=team_body(qualification=[same_club]),
        headers=organizer,
    )
    assert created.status_code == 201, created.text
    assert created.json()["qualification"] == [
        {
            "kind": "text",
            "bound": None,
            "threshold": None,
            "text": "všichni členové z jednoho klubu",
        }
    ]


def test_a_weapon_outside_the_categories_takes_free_text_only(client, auth_headers, engine):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    for weapon, material in (("KN", ""), ("LS", "Plastic")):
        refused = add(
            client,
            organizer,
            weapon=weapon,
            material=material,
            qualification=[NO_MEDAL, RANK_OUTSIDE_300],
        )
        assert refused.status_code == 422, weapon
        assert errors(refused) == [("qualification.1", "qualification_needs_rating_category")]

        accepted = add(
            client, organizer, weapon=weapon, material=material, qualification=[NO_MEDAL]
        )
        assert accepted.status_code == 201, accepted.text
        assert accepted.json()["hr_category"] is None


def test_a_repeated_bound_is_refused(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    top_300 = {"kind": "hr_rank", "bound": "reaches", "threshold": 300}
    top_100 = {"kind": "hr_rank", "bound": "reaches", "threshold": 100}
    refused = add(client, organizer, qualification=[top_300, top_100])
    assert refused.status_code == 422
    assert errors(refused) == [("qualification.1", "qualification_repeated_bound")]


def test_an_empty_range_is_refused_for_rating_and_for_rank(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    rating_below_1200 = {"kind": "hr_rating", "bound": "short_of", "threshold": 1200}
    refused = add(client, organizer, qualification=[RATING_AT_LEAST_1400, rating_below_1200])
    assert refused.status_code == 422
    assert errors(refused) == [
        ("qualification.0", "qualification_empty_range"),
        ("qualification.1", "qualification_empty_range"),
    ]

    # in the top 100 and outside the top 300 holds nobody: lower is better
    top_100 = {"kind": "hr_rank", "bound": "reaches", "threshold": 100}
    refused = add(client, organizer, qualification=[top_100, RANK_OUTSIDE_300])
    assert refused.status_code == 422
    assert errors(refused) == [
        ("qualification.0", "qualification_empty_range"),
        ("qualification.1", "qualification_empty_range"),
    ]

    # a band holds somebody, and is accepted
    top_300 = {"kind": "hr_rank", "bound": "reaches", "threshold": 300}
    outside_100 = {"kind": "hr_rank", "bound": "short_of", "threshold": 100}
    accepted = add(client, organizer, qualification=[top_300, outside_100])
    assert accepted.status_code == 201, accepted.text


def test_too_many_conditions_are_refused(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    nine = [{"kind": "text", "text": f"podmínka {n}"} for n in range(9)]
    refused = add(client, organizer, qualification=nine)
    assert refused.status_code == 422
    assert errors(refused) == [("qualification", "qualification_too_many")]
    assert add(client, organizer, qualification=nine[:8]).status_code == 201


def test_empty_free_text_is_refused(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    refused = add(client, organizer, qualification=[{"kind": "text", "text": "   "}])
    assert refused.status_code == 422
    assert errors(refused) == [("qualification.0.text", "too_short")]


def test_a_rating_above_its_ceiling_is_refused_where_a_rank_is_not(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    refused = add(
        client,
        organizer,
        qualification=[{"kind": "hr_rating", "bound": "reaches", "threshold": 6000}],
    )
    assert refused.status_code == 422
    assert errors(refused) == [("qualification.0.threshold", "out_of_range")]
    accepted = add(
        client,
        organizer,
        qualification=[{"kind": "hr_rank", "bound": "reaches", "threshold": 6000}],
    )
    assert accepted.status_code == 201, accepted.text


def test_changing_the_weapon_under_a_rating_condition_is_refused_and_changes_nothing(
    client, auth_headers, engine
):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    created = add(client, organizer, slug="Basic", qualification=[RATING_BELOW_1400])
    assert created.status_code == 201, created.text

    refused = patch(client, organizer, "Basic", body(slug="Basic", weapon="KN", capacity=12))
    assert refused.status_code == 422
    assert errors(refused) == [("qualification.0", "qualification_needs_rating_category")]

    refused = patch(
        client,
        organizer,
        "Basic",
        body(slug="Basic", kind="team", team_min=3, team_max=5),
    )
    assert refused.status_code == 422

    with Session(engine) as session:
        discipline = session.scalars(select(Discipline).where(Discipline.slug == "Basic")).one()
        assert (discipline.weapon, discipline.kind, discipline.capacity) == (
            "LS",
            DisciplineKind.INDIVIDUAL,
            10,
        )
    assert stored(engine, "Basic") == [
        (CriterionKind.HR_RATING, CriterionBound.SHORT_OF, 1400, None)
    ]


def test_an_omitted_list_leaves_the_conditions_and_a_given_one_replaces_them_in_order(
    client, auth_headers, engine
):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    add(client, organizer, slug="Basic", qualification=[RATING_BELOW_1400, NO_MEDAL])

    # a save of the row that never opened the dialog
    assert patch(client, organizer, "Basic", body(slug="Basic", capacity=20)).status_code == 200
    assert stored(engine, "Basic") == [
        (CriterionKind.HR_RATING, CriterionBound.SHORT_OF, 1400, None),
        (CriterionKind.TEXT, None, None, NO_MEDAL["text"]),
    ]

    replaced = patch(
        client,
        organizer,
        "Basic",
        body(slug="Basic", capacity=20, qualification=[NO_MEDAL, RANK_OUTSIDE_300]),
    )
    assert replaced.status_code == 200, replaced.text
    assert stored(engine, "Basic") == [
        (CriterionKind.TEXT, None, None, NO_MEDAL["text"]),
        (CriterionKind.HR_RANK, CriterionBound.SHORT_OF, 300, None),
    ]

    assert (
        patch(client, organizer, "Basic", body(slug="Basic", qualification=[])).status_code == 200
    )
    assert stored(engine, "Basic") == []


def test_criteria_stay_editable_on_a_frozen_discipline(client, auth_headers, engine):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    add(client, organizer, slug="LS")
    publish(client, organizer, SLUG)
    fencer = auth_headers(email="f@example.com", name="F")
    registered = client.post(
        f"/api/tournaments/{SLUG}/register", json={"disciplines": ["LS"]}, headers=fencer
    )
    assert registered.status_code == 201, registered.text
    assert console_discipline(client, organizer, "LS")["identity_frozen"] is True

    edited = patch(client, organizer, "LS", body(slug="LS", qualification=[RATING_BELOW_1400]))
    assert edited.status_code == 200, edited.text
    assert edited.json()["identity_frozen"] is True
    assert stored(engine, "LS") == [(CriterionKind.HR_RATING, CriterionBound.SHORT_OF, 1400, None)]


# --- which conditions are in force ------------------------------------------


def test_in_force_is_empty_with_the_feature_off_and_skips_an_unmapped_rating_condition():
    tournament = Tournament(feature_qualification=False, hr_category_map={})
    messer = Discipline(
        tournament=tournament, weapon="ME", gender="", material="", kind=DisciplineKind.INDIVIDUAL
    )
    messer.criteria = [
        DisciplineCriterion(
            ordinal=0, kind=CriterionKind.HR_RATING, bound=CriterionBound.REACHES, threshold=900
        ),
        DisciplineCriterion(ordinal=1, kind=CriterionKind.TEXT, text="jen dospělí"),
    ]
    assert qualification.in_force(tournament, messer) == []

    tournament.feature_qualification = True
    # messer has no official category, so only the text is in force
    assert [c.kind for c in qualification.in_force(tournament, messer)] == [CriterionKind.TEXT]

    tournament.hr_category_map = {"ME": "Mixed & Men's Steel Messer"}
    assert [c.kind for c in qualification.in_force(tournament, messer)] == [
        CriterionKind.HR_RATING,
        CriterionKind.TEXT,
    ]


def test_a_rating_condition_is_kept_but_withdrawn_once_its_code_stops_mapping(
    client, auth_headers, engine
):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    client.patch(
        f"/api/tournaments/{SLUG}",
        json={"hr_category_map": {"ME": "Mixed & Men's Steel Messer"}},
        headers=organizer,
    )
    created = add(client, organizer, slug="ME", weapon="ME", qualification=[RATING_BELOW_1400])
    assert created.status_code == 201, created.text
    assert created.json()["hr_category"] == "Mixed & Men's Steel Messer"

    client.patch(f"/api/tournaments/{SLUG}", json={"hr_category_map": {}}, headers=organizer)
    assert console_discipline(client, organizer, "ME")["qualification"] == []
    assert stored(engine, "ME") == [(CriterionKind.HR_RATING, CriterionBound.SHORT_OF, 1400, None)]


def test_the_public_detail_carries_conditions_only_while_the_feature_is_on(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    add(client, organizer, slug="Basic", qualification=[RATING_BELOW_1400])
    add(client, organizer, slug="Elite", qualification=[RATING_AT_LEAST_1400])
    publish(client, organizer, SLUG)

    public = client.get(f"/api/tournaments/{SLUG}/public").json()
    by_slug = {d["slug"]: d for d in public["disciplines"]}
    assert by_slug["Basic"]["qualification"] == [
        {"kind": "hr_rating", "bound": "short_of", "threshold": 1400, "text": None}
    ]
    # the category map is the organizer's: no discipline names its category
    assert all("hr_category" not in d for d in public["disciplines"])

    set_features(client, organizer, SLUG, feature_qualification=False)
    public = client.get(f"/api/tournaments/{SLUG}/public").json()
    assert all(d["qualification"] == [] for d in public["disciplines"])
    assert all("hr_category" not in d for d in public["disciplines"])
    # and the console reads what the fencer reads
    assert console_discipline(client, organizer, "Basic")["qualification"] == []

    set_features(client, organizer, SLUG, feature_qualification=True)
    assert console_discipline(client, organizer, "Basic")["qualification"] == [
        {"kind": "hr_rating", "bound": "short_of", "threshold": 1400, "text": None}
    ]


def test_conditions_saved_with_the_feature_off_do_not_turn_it_on(client, auth_headers, engine):
    organizer = auth_headers()
    make_cup(client, organizer)
    created = add(client, organizer, slug="LS", qualification=[NO_MEDAL])
    assert created.status_code == 201, created.text
    assert created.json()["qualification"] == []
    assert stored(engine, "LS") == [(CriterionKind.TEXT, None, None, NO_MEDAL["text"])]
    assert (
        client.get(f"/api/tournaments/{SLUG}", headers=organizer).json()["feature_qualification"]
        is False
    )


def test_the_features_endpoint_writes_no_condition(client, auth_headers, engine):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    add(client, organizer, slug="Basic", qualification=[RATING_BELOW_1400, NO_MEDAL])
    before = stored(engine, "Basic")

    set_features(client, organizer, SLUG)
    assert stored(engine, "Basic") == before
    set_features(client, organizer, SLUG, feature_qualification=True)
    assert stored(engine, "Basic") == before


def test_changing_conditions_moves_no_registration_and_sends_no_mail(client, auth_headers, engine):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    add(client, organizer, slug="LS", capacity=2)
    publish(client, organizer, SLUG)
    for n in range(3):
        fencer = auth_headers(email=f"f{n}@example.com", name=f"F{n}")
        response = client.post(
            f"/api/tournaments/{SLUG}/register", json={"disciplines": ["LS"]}, headers=fencer
        )
        assert response.status_code == 201, response.text

    def standing():
        with Session(engine) as session:
            registrations = session.scalars(select(Registration).order_by(Registration.id)).all()
            return [
                (
                    r.state,
                    r.total_amount,
                    [(e.discipline_id, e.is_substitute, e.queued_since) for e in r.entries],
                )
                for r in registrations
            ], session.scalar(select(func.count()).select_from(OutgoingMail))

    before = standing()
    edited = patch(
        client, organizer, "LS", body(slug="LS", capacity=2, qualification=[RATING_BELOW_1400])
    )
    assert edited.status_code == 200, edited.text
    assert standing() == before


# --- the export document ------------------------------------------------------


def _exported(client, organizer) -> dict:
    publish(client, organizer, SLUG)
    response = client.get(f"/api/tournaments/{SLUG}/export/json", headers=organizer)
    assert response.status_code == 200, response.text
    return response.json()


def _restored(engine, slug: str) -> Tournament:
    session = Session(engine)
    return session.scalars(select(Tournament).where(Tournament.slug == slug)).one()


def test_conditions_round_trip_at_v25(client, auth_headers, engine):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    add(client, organizer, slug="Basic", qualification=[RATING_BELOW_1400, NO_MEDAL])
    document = _exported(client, organizer)
    assert document["schema_version"] >= 25
    document["tournament"]["slug"] = "cup-copy"

    response = post_restore(client, organizer, document)
    assert response.status_code == 201, response.text
    restored = _restored(engine, "cup-copy")
    assert restored.feature_qualification is True
    basic = next(d for d in restored.disciplines if d.slug == "Basic")
    assert [(c.ordinal, c.kind, c.bound, c.threshold, c.text) for c in basic.criteria] == [
        (0, CriterionKind.HR_RATING, CriterionBound.SHORT_OF, 1400, None),
        (1, CriterionKind.TEXT, None, None, NO_MEDAL["text"]),
    ]


def test_a_v24_document_restores_with_no_conditions_and_the_feature_off(
    client, auth_headers, engine
):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True)
    add(client, organizer, slug="Basic", qualification=[RATING_BELOW_1400])
    document = _exported(client, organizer)
    document["schema_version"] = 24
    document["tournament"]["slug"] = "cup-copy"
    del document["tournament"]["feature_qualification"]

    response = post_restore(client, organizer, document)
    assert response.status_code == 201, response.text
    restored = _restored(engine, "cup-copy")
    assert restored.feature_qualification is False
    assert all(d.criteria == [] for d in restored.disciplines)


def test_a_document_with_a_rating_condition_on_a_team_discipline_is_refused(
    client, auth_headers, engine
):
    organizer = auth_headers()
    make_cup(client, organizer, feature_qualification=True, feature_teams=True)
    client.post(f"/api/tournaments/{SLUG}/disciplines", json=team_body(), headers=organizer)
    document = _exported(client, organizer)
    document["tournament"]["slug"] = "cup-copy"
    document["disciplines"][0]["qualification"] = [RATING_AT_LEAST_1400]

    response = post_restore(client, organizer, document)
    assert response.status_code == 422
    assert errors(response) == [("qualification.0", "qualification_needs_rating_category")]
    with Session(engine) as session:
        assert session.scalar(select(Tournament).where(Tournament.slug == "cup-copy")) is None
