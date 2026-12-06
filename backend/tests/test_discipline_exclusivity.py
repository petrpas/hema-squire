"""Exclusive pairs of individual disciplines (spec discipline-exclusivity,
data-export; change add-discipline-exclusivity).

A tournament states which of its individual disciplines a fencer may not enter
together. The default is a seed written when a discipline is created, men's x
women's of one weapon and material, and nothing re-seeds it after. Only the
fencer's own submissions are bound, and only on a pair the submission newly
creates: what a registration already holds stays, and the organizer is never
bound at all — that is how an exception is granted.
"""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app import exclusivity
from app.export_json import SCHEMA_VERSION
from app.importer import get_import_parser
from app.mail import get_mailer
from app.main import app
from app.models import (
    Discipline,
    DisciplineExclusion,
    DisciplineKind,
    Registration,
    RegistrationState,
    Tournament,
)
from tests.conftest import post_restore, publish
from tests.test_demotion import CollectingMailer, db_session, make_cup
from tests.test_discipline_amendment import amend as console_amend
from tests.test_issuing import import_roster, issue, row, sheet_rows
from tests.test_issuing import setup as issuing_setup

# --- fixtures and helpers --------------------------------------------------


@pytest.fixture
def mailbox():
    mailer = CollectingMailer()
    app.dependency_overrides[get_mailer] = lambda: mailer
    yield mailer
    app.dependency_overrides.pop(get_mailer, None)


def add(client, organizer, slug, weapon, *, gender="", material="", kind="individual", cup="cup"):
    body = {
        "slug": slug,
        "weapon": weapon,
        "gender": gender,
        "material": material,
        "kind": kind,
        "capacity": 10,
        "fee": 1000,
    }
    if kind == "team":
        body |= {"team_min": 2, "team_max": 3}
    response = client.post(f"/api/tournaments/{cup}/disciplines", json=body, headers=organizer)
    assert response.status_code == 201, response.text
    return response.json()


def draft(client, organizer, slug="cup"):
    response = client.post(
        "/api/tournaments",
        json={"slug": slug, "display_name": slug.title(), "date": "2099-12-05"},
        headers=organizer,
    )
    assert response.status_code == 201, response.text


def console(client, organizer, slug="cup") -> dict:
    response = client.get(f"/api/tournaments/{slug}", headers=organizer)
    assert response.status_code == 200, response.text
    return response.json()


def stated(client, organizer, slug="cup") -> list[list[str]]:
    return [list(pair) for pair in console(client, organizer, slug)["exclusive_pairs"]]


def put_pairs(client, organizer, pairs, slug="cup"):
    return client.put(
        f"/api/tournaments/{slug}/discipline-exclusions",
        json={"pairs": pairs},
        headers=organizer,
    )


def cup(client, organizer, **capacities):
    """A published automatic tournament offering Rapier and Sabre (open) and
    Longsword Men and Women, each priced at 1000."""
    make_cup(client, organizer, capacities={"RA": 10, "SA": 10, **capacities})
    add(client, organizer, "LSM", "LS", gender="M")
    add(client, organizer, "LSW", "LS", gender="W")


def register(client, fencer, disciplines, **extra):
    return client.post(
        "/api/tournaments/cup/register",
        json={"disciplines": list(disciplines), **extra},
        headers=fencer,
    )


def amend(client, fencer, disciplines, **extra):
    return client.post(
        "/api/tournaments/cup/my-registration/amend",
        json={"disciplines": list(disciplines), **extra},
        headers=fencer,
    )


def registration_by_vs(vs: int) -> Registration:
    registration = db_session().scalar(select(Registration).where(Registration.vs == vs))
    assert registration is not None
    return registration


def slugs_of(registration: Registration) -> set[str]:
    return {entry.discipline.slug for entry in registration.entries}


def held_by(vs: int) -> set[str]:
    return slugs_of(registration_by_vs(vs))


def counts() -> tuple[int, int]:
    """Registrations, and variable symbols drawn."""
    session = db_session()
    return (
        session.scalar(select(func.count()).select_from(Registration)) or 0,
        session.scalar(select(func.sum(Tournament.vs_next_seq))) or 0,
    )


# --- the seed --------------------------------------------------------------


def discipline(weapon, gender="", material="", kind=DisciplineKind.INDIVIDUAL) -> Discipline:
    return Discipline(weapon=weapon, gender=gender, material=material, kind=kind)


# the classification table the frontend's `exclusivity.test.ts` states too
SEED_TABLE = [
    ("M/W", discipline("LS", "M"), discipline("LS", "W"), True),
    ("M/O", discipline("LS", "M"), discipline("LS"), False),
    ("W/O", discipline("LS", "W"), discipline("LS"), False),
    ("same classification", discipline("LS"), discipline("LS"), False),
    ("same gender", discipline("LS", "M"), discipline("LS", "M"), False),
    ("steel/plastic", discipline("LS", "M"), discipline("LS", "W", "Plastic"), False),
    ("other weapon", discipline("LS", "M"), discipline("SA", "W"), False),
    ("custom weapon", discipline("Dussack", "M"), discipline("Dussack", "W"), True),
    (
        "team",
        discipline("LS", "M"),
        discipline("LS", "W", kind=DisciplineKind.TEAM),
        False,
    ),
]


@pytest.mark.parametrize(("case", "a", "b", "expected"), SEED_TABLE, ids=[c[0] for c in SEED_TABLE])
def test_the_seed_rule(case, a, b, expected):
    assert exclusivity.opposed(a, b) is expected
    assert exclusivity.opposed(b, a) is expected


def test_women_beside_men_is_seeded_and_open_combines(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "LSM", "LS", gender="M")
    add(client, organizer, "LSW", "LS", gender="W")
    add(client, organizer, "LS", "LS")
    add(client, organizer, "PLSW", "LS", gender="W", material="Plastic")
    add(client, organizer, "TLSW", "LS", gender="W", kind="team")

    assert stated(client, organizer) == [["LSM", "LSW"]]


def test_tiers_combine_by_default(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "Basic", "LS")
    add(client, organizer, "Elite", "LS")

    assert stated(client, organizer) == []


def edit(client, organizer, slug, **changes):
    current = next(d for d in console(client, organizer)["disciplines"] if d["slug"] == slug)
    body = {
        key: current[key]
        for key in ("slug", "weapon", "gender", "material", "kind", "capacity", "fee")
    } | {"team_min": current["team_min"], "team_max": current["team_max"]}
    body |= changes
    response = client.patch(
        f"/api/tournaments/cup/disciplines/{slug}", json=body, headers=organizer
    )
    assert response.status_code == 200, response.text


def test_a_correction_after_saving_seeds_nothing_and_clears_nothing(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "A", "LS", gender="M")
    add(client, organizer, "B", "LS", gender="M")

    edit(client, organizer, "B", gender="W")
    assert stated(client, organizer) == []

    add(client, organizer, "C", "SA", gender="M")
    add(client, organizer, "D", "SA", gender="W")
    edit(client, organizer, "D", gender="")
    assert stated(client, organizer) == [["C", "D"]]


def test_becoming_a_team_discipline_drops_its_pairs(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "LSM", "LS", gender="M")
    add(client, organizer, "LSW", "LS", gender="W")
    add(client, organizer, "SAM", "SA", gender="M")
    add(client, organizer, "SAW", "SA", gender="W")
    assert put_pairs(client, organizer, [["LSM", "LSW"], ["LSW", "SAM"], ["SAM", "SAW"]]).is_success

    edit(client, organizer, "LSW", kind="team", team_min=2, team_max=3)

    assert stated(client, organizer) == [["SAM", "SAW"]]


def test_deleting_a_discipline_drops_its_pairs_and_no_other(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "LSM", "LS", gender="M")
    add(client, organizer, "LSW", "LS", gender="W")
    add(client, organizer, "SAM", "SA", gender="M")
    add(client, organizer, "SAW", "SA", gender="W")

    assert (
        client.delete("/api/tournaments/cup/disciplines/LSW", headers=organizer).status_code == 204
    )

    assert stated(client, organizer) == [["SAM", "SAW"]]
    assert db_session().scalar(select(func.count()).select_from(DisciplineExclusion)) == 1


# --- the endpoint ----------------------------------------------------------


def test_the_set_is_replaced_whole_and_duplicates_are_one_pair(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "LSM", "LS", gender="M")
    add(client, organizer, "LSW", "LS", gender="W")
    add(client, organizer, "Basic", "LS")
    add(client, organizer, "Elite", "LS")

    response = put_pairs(client, organizer, [["Elite", "Basic"], ["Basic", "Elite"]])

    assert response.status_code == 200, response.text
    assert response.json()["exclusive_pairs"] == [["Basic", "Elite"]]
    assert stated(client, organizer) == [["Basic", "Elite"]]


@pytest.mark.parametrize(
    ("pair", "code"),
    [
        (["LSM", "Nope"], "exclusion_unknown_discipline"),
        (["LSM", "TLS"], "exclusion_team_discipline"),
        (["LSM", "LSM"], "exclusion_same_discipline"),
    ],
)
def test_a_malformed_pair_stores_nothing(client, auth_headers, pair, code):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "LSM", "LS", gender="M")
    add(client, organizer, "LSW", "LS", gender="W")
    add(client, organizer, "TLS", "LS", kind="team")

    response = put_pairs(client, organizer, [pair])

    assert response.status_code == 422
    assert response.json()["detail"] == code
    assert stated(client, organizer) == [["LSM", "LSW"]]


def test_accepted_on_a_manual_tournament(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "LSM", "LS", gender="M")
    add(client, organizer, "LSW", "LS", gender="W")
    kept = client.patch(
        "/api/tournaments/cup/registrations-kept-by",
        json={"registrations_kept_by": "organizer"},
        headers=organizer,
    )
    assert kept.status_code == 200, kept.text

    assert put_pairs(client, organizer, []).status_code == 200
    assert stated(client, organizer) == []


def test_a_pair_reads_from_either_side(client, auth_headers):
    organizer = auth_headers()
    cup(client, organizer)
    men = auth_headers(email="m@example.com", name="M")
    women = auth_headers(email="w@example.com", name="W")
    assert register(client, men, ["LSM"]).status_code == 201
    assert register(client, women, ["LSW"]).status_code == 201

    assert amend(client, men, ["LSM", "LSW"]).status_code == 422
    assert amend(client, women, ["LSW", "LSM"]).status_code == 422


def test_pairs_held_counts_live_registrations_only(client, auth_headers, mailbox):
    organizer = auth_headers()
    cup(client, organizer)
    for name in ("One", "Two", "Gone"):
        fencer = auth_headers(email=f"{name.lower()}@example.com", name=name)
        assert register(client, fencer, ["RA", "SA"]).status_code == 201
        if name == "Gone":
            cancelled = client.post("/api/tournaments/cup/my-registration/cancel", headers=fencer)
            assert cancelled.status_code == 200, cancelled.text

    held = console(client, organizer)["pairs_held"]

    assert held == [{"a": "RA", "b": "SA", "count": 2}]


def test_changing_the_pairs_moves_nobody_and_mails_nobody(client, auth_headers, mailbox):
    organizer = auth_headers()
    cup(client, organizer)
    for name in ("One", "Two", "Three"):
        fencer = auth_headers(email=f"{name.lower()}@example.com", name=name)
        assert register(client, fencer, ["RA", "SA"]).status_code == 201
    session = db_session()
    before = {
        r.id: (sorted((e.discipline.slug, e.is_substitute) for e in r.entries), r.total_amount)
        for r in session.scalars(select(Registration))
    }
    sent = len(mailbox.sent)

    assert put_pairs(client, organizer, [["RA", "SA"]]).status_code == 200

    session = db_session()
    after = {
        r.id: (sorted((e.discipline.slug, e.is_substitute) for e in r.entries), r.total_amount)
        for r in session.scalars(select(Registration))
    }
    assert after == before
    assert len(mailbox.sent) == sent


# --- the fencer's submissions ----------------------------------------------


def test_both_sides_submitted_are_refused_and_nothing_is_written(client, auth_headers, mailbox):
    organizer = auth_headers()
    cup(client, organizer)
    fencer = auth_headers(email="f@example.com", name="F")
    before, sent = counts(), len(mailbox.sent)

    response = register(client, fencer, ["LSM", "LSW"])

    assert response.status_code == 422
    assert response.json()["detail"] == {"exclusive_disciplines": [["LSM", "LSW"]]}
    assert counts() == before
    assert len(mailbox.sent) == sent


def test_a_guest_submission_is_refused_alike(client, auth_headers, mailbox):
    organizer = auth_headers()
    cup(client, organizer)
    before, sent = counts(), len(mailbox.sent)

    response = client.post(
        "/api/tournaments/cup/guest-register",
        json={
            "disciplines": ["LSW", "LSM"],
            "guest": {"email": "g@example.com", "display_name": "Guest", "language": "cs"},
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == {"exclusive_disciplines": [["LSW", "LSM"]]}
    assert counts() == before
    assert len(mailbox.sent) == sent


def test_a_registration_again_after_cancelling_is_checked_as_new(client, auth_headers, mailbox):
    organizer = auth_headers()
    cup(client, organizer)
    fencer = auth_headers(email="f@example.com", name="F")
    assert register(client, fencer, ["RA", "SA"]).status_code == 201
    assert put_pairs(client, organizer, [["RA", "SA"]]).status_code == 200
    assert client.post("/api/tournaments/cup/my-registration/cancel", headers=fencer).is_success

    again = register(client, fencer, ["RA", "SA"])

    assert again.status_code == 422
    assert again.json()["detail"] == {"exclusive_disciplines": [["RA", "SA"]]}


def test_a_pair_made_exclusive_after_registering_survives_an_amendment(
    client, auth_headers, mailbox
):
    organizer = auth_headers()
    cup(client, organizer)
    fencer = auth_headers(email="f@example.com", name="F")
    registered = register(client, fencer, ["RA", "SA"])
    assert registered.status_code == 201
    assert put_pairs(client, organizer, [["RA", "SA"]]).status_code == 200

    response = amend(client, fencer, ["RA", "SA"], notes="t-shirt M")

    assert response.status_code == 200, response.text
    assert held_by(registered.json()["vs"]) == {"RA", "SA"}


def test_a_pair_given_up_is_not_taken_up_again(client, auth_headers, mailbox):
    organizer = auth_headers()
    cup(client, organizer)
    fencer = auth_headers(email="f@example.com", name="F")
    assert register(client, fencer, ["RA", "SA"]).status_code == 201
    assert put_pairs(client, organizer, [["RA", "SA"]]).status_code == 200

    assert amend(client, fencer, ["RA"]).status_code == 200
    again = amend(client, fencer, ["RA", "SA"])

    assert again.status_code == 422
    assert again.json()["detail"] == {"exclusive_disciplines": [["RA", "SA"]]}


def test_a_held_pair_allows_a_third_discipline_unless_it_is_exclusive(
    client, auth_headers, mailbox
):
    """Held is per pair: keeping Rapier and Sabre does not lift a pair either
    of them forms with something new."""
    organizer = auth_headers()
    cup(client, organizer)
    fencer = auth_headers(email="f@example.com", name="F")
    assert register(client, fencer, ["RA", "SA"]).status_code == 201
    assert put_pairs(client, organizer, [["RA", "SA"], ["SA", "LSW"]]).status_code == 200

    assert amend(client, fencer, ["RA", "SA", "LSM"]).status_code == 200
    refused = amend(client, fencer, ["RA", "SA", "LSM", "LSW"])

    assert refused.status_code == 422
    assert refused.json()["detail"] == {"exclusive_disciplines": [["SA", "LSW"]]}


def test_the_previews_price_an_exclusive_pair(client, auth_headers, mailbox):
    organizer = auth_headers()
    cup(client, organizer)
    preview = client.post(
        "/api/tournaments/cup/price-preview", json={"disciplines": ["LSM", "LSW"]}
    )
    assert preview.status_code == 200, preview.text

    fencer = auth_headers(email="f@example.com", name="F")
    assert register(client, fencer, ["LSM"]).status_code == 201
    amended = client.post(
        "/api/tournaments/cup/my-registration/price-preview",
        json={"disciplines": ["LSM", "LSW"]},
        headers=fencer,
    )
    assert amended.status_code == 200, amended.text
    placement = client.post(
        "/api/tournaments/cup/my-registration/amend/preview",
        json={"disciplines": ["LSM", "LSW"]},
        headers=fencer,
    )
    assert placement.status_code == 200, placement.text


# --- the organizer is never bound ------------------------------------------


def test_an_exception_granted_at_the_console_survives_the_fencers_amendment(
    client, auth_headers, mailbox
):
    organizer = auth_headers()
    cup(client, organizer)
    assert put_pairs(client, organizer, [["RA", "SA"]]).status_code == 200
    fencer = auth_headers(email="jan@example.com", name="Jan")
    registered = register(client, fencer, ["RA"])
    assert registered.status_code == 201
    vs = registered.json()["vs"]

    granted = console_amend(client, organizer, f"reg:{registration_by_vs(vs).id}", ["RA", "SA"])
    assert granted.status_code == 201, granted.text
    assert held_by(vs) == {"RA", "SA"}

    # an item-only change on the fencer's side keeps the pair
    kept = amend(client, fencer, ["RA", "SA"], notes="po turnaji zůstanu")
    assert kept.status_code == 200, kept.text
    assert held_by(vs) == {"RA", "SA"}


def test_a_hand_entry_takes_both(client, auth_headers, mailbox):
    organizer = auth_headers()
    cup(client, organizer)

    response = client.post(
        "/api/tournaments/cup/manual-rows",
        json={
            "name": "Door Fencer",
            "nationality": "CZ",
            "email": "door@example.com",
            "disciplines": ["LSM", "LSW"],
        },
        headers=organizer,
    )

    assert response.status_code == 201, response.text
    registration = db_session().get(Registration, response.json()["registration_id"])
    assert registration is not None
    assert slugs_of(registration) == {"LSM", "LSW"}


@pytest.mark.usefixtures("before_manual_entry_registers")
def test_issuing_an_imported_row_naming_both(client, auth_headers, mailbox):
    organizer = auth_headers()
    issuing_setup(client, organizer)
    assert put_pairs(client, organizer, [["SA", "SB"]]).status_code == 200

    import_roster(client, organizer, [row("Jan", "jan@example.com", disciplines="SA|SB")])
    issue(client, organizer)

    registration = db_session().scalar(select(Registration))
    assert registration is not None
    assert registration.state is RegistrationState.RESERVED
    assert slugs_of(registration) == {"SA", "SB"}
    assert sheet_rows(client, organizer)
    app.dependency_overrides.pop(get_import_parser, None)


# --- the public detail -----------------------------------------------------


def test_the_public_detail_carries_the_pairs(client, auth_headers):
    organizer = auth_headers()
    cup(client, organizer)

    detail = client.get("/api/tournaments/cup/public")

    assert detail.status_code == 200
    assert detail.json()["exclusive_pairs"] == [["LSM", "LSW"]]
    assert "pairs_held" not in detail.json()


# --- export v26 ------------------------------------------------------------


def exported(client, organizer) -> dict:
    """The document of the draft built by the test, published first: an
    export is refused on a draft."""
    client.patch(
        "/api/tournaments/cup",
        json={"city": "Brno", "organizers": [{"name": "Org", "link": None}]},
        headers=organizer,
    )
    publish(client, organizer, "cup")
    response = client.get("/api/tournaments/cup/export/json", headers=organizer)
    assert response.status_code == 200, response.text
    return response.json()


def renamed(document: dict, slug: str) -> dict:
    """The same document under another slug, so it restores beside its
    original; its series is renumbered there as a taken one is."""
    return document | {"tournament": document["tournament"] | {"slug": slug}}


def test_pairs_round_trip(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "LSM", "LS", gender="M")
    add(client, organizer, "LSW", "LS", gender="W")
    add(client, organizer, "Basic", "LS")
    add(client, organizer, "Elite", "LS")
    assert put_pairs(client, organizer, [["Basic", "Elite"]]).status_code == 200

    document = exported(client, organizer)
    assert document["schema_version"] == SCHEMA_VERSION == 26
    assert document["exclusive_pairs"] == [["Basic", "Elite"]]

    restored = post_restore(client, organizer, renamed(document, "copy"))

    assert restored.status_code == 201, restored.text
    assert stated(client, organizer, "copy") == [["Basic", "Elite"]]


def test_an_older_document_restores_with_the_seed(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "SAM", "SA", gender="M")
    add(client, organizer, "SAW", "SA", gender="W")
    add(client, organizer, "RA", "RA")
    assert put_pairs(client, organizer, [["SAM", "RA"]]).status_code == 200
    document = exported(client, organizer)
    document = renamed(document, "old") | {"schema_version": 25}
    del document["exclusive_pairs"]

    restored = post_restore(client, organizer, document)

    assert restored.status_code == 201, restored.text
    assert stated(client, organizer, "old") == [["SAM", "SAW"]]


def test_a_pair_naming_a_team_discipline_refuses_the_document(client, auth_headers):
    organizer = auth_headers()
    draft(client, organizer)
    add(client, organizer, "LSM", "LS", gender="M")
    add(client, organizer, "TLS", "LS", kind="team")
    document = exported(client, organizer)
    document = renamed(document, "bad") | {"exclusive_pairs": [["LSM", "TLS"]]}

    restored = post_restore(client, organizer, document)

    assert restored.status_code == 422
    assert client.get("/api/tournaments/bad", headers=organizer).status_code == 404


# --- the migration's backfill ----------------------------------------------

BACKEND_DIR = Path(__file__).resolve().parent.parent
PREVIOUS_REVISION = "e2b6d8f0a4c7"
REVISION = "f3a9c1e7b5d2"


def _run_alembic(*args: str, db_path: Path) -> subprocess.CompletedProcess:
    env = {**os.environ, "HEMA_SQUIRE_DATABASE_URL": f"sqlite:///{db_path}"}
    return subprocess.run(  # noqa: S603 - the interpreter running these tests
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def _insert_filled(conn: sqlite3.Connection, table: str, values: dict[str, object]) -> None:
    """A row with every NOT NULL column filled, whatever the schema at this
    revision demands, so the test does not restate it."""
    for _, name, kind, notnull, default, _ in conn.execute(f"PRAGMA table_info({table})"):
        if name in values or not notnull or default is not None or name == "id":
            continue
        kind = kind.upper()
        if "INT" in kind or "BOOL" in kind:
            values[name] = 2099 if name == "vs_year" else 0
        elif "DATE" in kind:
            values[name] = "2099-12-05"
        elif "JSON" in kind:
            values[name] = "[]"
        else:
            values[name] = "x"
    names = ", ".join(values)
    marks = ", ".join("?" for _ in values)
    conn.execute(f"INSERT INTO {table} ({names}) VALUES ({marks})", tuple(values.values()))  # noqa: S608 - names from the schema itself


# (id, tournament, weapon, gender, material, kind)
BACKFILL_ROWS = [
    (1, 1, "LS", "M", "", "individual"),
    (2, 1, "LS", "W", "", "individual"),
    (3, 1, "LS", "", "", "individual"),
    (4, 1, "LS", "W", "Plastic", "individual"),
    (5, 1, "LS", "W", "", "team"),
    (6, 1, "SA", "W", "", "individual"),
    (7, 1, "SA", "M", "", "individual"),
    (8, 1, "LS", "W", "", "individual"),
    (9, 2, "LS", "M", "", "individual"),
]


def test_the_backfill_matches_the_seed(tmp_path):
    db_path = tmp_path / "backfill.sqlite"
    assert _run_alembic("upgrade", PREVIOUS_REVISION, db_path=db_path).returncode == 0
    with sqlite3.connect(db_path) as conn:
        for tid in (1, 2):
            _insert_filled(conn, "tournaments", {"id": tid, "slug": f"t{tid}", "vs_series": tid})
        for did, tid, weapon, gender, material, kind in BACKFILL_ROWS:
            _insert_filled(
                conn,
                "disciplines",
                {
                    "id": did,
                    "tournament_id": tid,
                    "slug": f"D{did}",
                    "weapon": weapon,
                    "gender": gender,
                    "material": material,
                    "kind": kind,
                },
            )

    result = _run_alembic("upgrade", REVISION, db_path=db_path)
    assert result.returncode == 0, result.stderr

    with sqlite3.connect(db_path) as conn:
        written = set(
            conn.execute("SELECT discipline_a_id, discipline_b_id FROM discipline_exclusions")
        )
    disciplines = {
        did: (tid, discipline(weapon, gender, material, DisciplineKind(kind)))
        for did, tid, weapon, gender, material, kind in BACKFILL_ROWS
    }
    expected = {
        (a, b)
        for a, (ta, da) in disciplines.items()
        for b, (tb, db) in disciplines.items()
        if a < b and ta == tb and exclusivity.opposed(da, db)
    }
    assert written == expected == {(1, 2), (6, 7), (1, 8)}

    assert _run_alembic("downgrade", PREVIOUS_REVISION, db_path=db_path).returncode == 0
