"""The import pipeline through v1 (spec public-api, What v1 offers; A v1
operation does what the console does; Long-running work is started and then
read; Files travel as files)."""

import pytest
from conftest import publish

from app.dedup import MergeProposal, ThreeBands, default_merge, get_dedup_llm
from app.hr_match import HRMatchResult, get_hr_matcher
from app.importer import ParsedFencer, get_import_parser
from app.main import app
from tests.api_v1.v1_support import V1, add_discipline, codes, create, v1_token

CSV = (
    "Time,Name,Club,Nationality,Disciplines\n"
    "1.4.2026 10:00:00,Jana Nová,Šerm Brno,CZ,LS\n"
    "1.4.2026 10:05:00,Petr Malý,Šerm Praha,CZ,LS\n"
    "2.4.2026 09:00:00,Jana Nová,Šerm Brno,CZ,LS\n"
)


class TableParser:
    def parse_batch(self, rows, disciplines, rentals):
        return [
            ParsedFencer(
                registration_time="2026-04-01T10:00:00",
                name=raw["Name"],
                club=raw["Club"],
                nationality=raw["Nationality"],
                disciplines=["LS"],
            )
            for raw in rows
        ]


class NobodyMatcher:
    def match(self, fencers, candidates):
        return [
            HRMatchResult(
                name=fencer.get("name") or "",
                club=fencer.get("club"),
                hr_id=None,
                matched_name=None,
                matched_club=None,
                nationality=fencer.get("nationality"),
            )
            for fencer in fencers
        ]


class SameNameDedup:
    """Calls rows of one name likely the same person."""

    def propose_merge(self, records, language):
        return MergeProposal(fields=default_merge(records), note="same name")

    def classify(self, records):
        by_name: dict[str, list[str]] = {}
        for record in records:
            by_name.setdefault(record["name"], []).append(record["id"])
        return ThreeBands(likely=[ids for ids in by_name.values() if len(ids) > 1])


@pytest.fixture
def models():
    app.dependency_overrides[get_import_parser] = TableParser
    app.dependency_overrides[get_hr_matcher] = NobodyMatcher
    app.dependency_overrides[get_dedup_llm] = SameNameDedup


def manual_tournament(client, organizer, token, slug):
    """A published manual tournament with one priced discipline: what takes a
    table. Publishing stays in the browser, so the session publishes."""
    create(client, token, slug)
    add_discipline(client, token, slug)
    client.patch(f"{V1}/tournaments/{slug}/mode", json={"mode": "manual"}, headers=token)
    client.patch(
        f"{V1}/tournaments/{slug}",
        json={"external_registration_url": "https://example.com/register"},
        headers=token,
    )
    publish(client, organizer, slug)


def _projection(rows: list[dict]) -> list[tuple]:
    """What the two paths must agree on, without the keys each tournament
    numbers for itself."""
    return sorted(
        (
            row.get("number"),
            row.get("name"),
            row.get("club"),
            tuple(row.get("disciplines") or ()),
            row.get("_merged_into") is not None,
            bool(row.get("_deleted")),
        )
        for row in rows
    )


def _through_v1(client, token, slug) -> list[dict]:
    upload = client.post(
        f"{V1}/tournaments/{slug}/import",
        files={"file": ("regs.csv", CSV.encode(), "text/csv")},
        headers=token,
    )
    assert upload.status_code == 202, upload.text
    parse = upload.json()["operation_id"]
    assert parse is not None
    operation = client.get(f"{V1}/tournaments/{slug}/operations/{parse}", headers=token).json()
    assert (operation["kind"], operation["status"]) == ("parse", "done")

    match = client.post(f"{V1}/tournaments/{slug}/import/match", headers=token)
    assert match.status_code == 202, match.text
    dedup = client.post(f"{V1}/tournaments/{slug}/import/dedup", headers=token)
    assert dedup.status_code == 202, dedup.text
    finished = client.get(
        f"{V1}/tournaments/{slug}/operations/{dedup.json()['operation_id']}", headers=token
    ).json()
    assert finished["status"] == "done"

    groups = client.get(f"{V1}/tournaments/{slug}/import/dedup/groups", headers=token).json()
    assert [(g["kind"], g["verdict"]) for g in groups] == [("likely", "pending")]
    decided = client.post(
        f"{V1}/tournaments/{slug}/import/dedup/decide",
        json={"key": groups[0]["key"], "accept": True},
        headers=token,
    )
    assert decided.json() == {"status": "merged"}
    return client.get(f"{V1}/tournaments/{slug}/fencers", headers=token).json()["rows"]


def _through_the_console(client, organizer, slug) -> list[dict]:
    base = f"/api/tournaments/{slug}"
    client.post(
        f"{base}/import", files={"file": ("regs.csv", CSV.encode(), "text/csv")}, headers=organizer
    )
    client.post(f"{base}/import/match", headers=organizer)
    client.post(f"{base}/import/dedup", headers=organizer)
    groups = client.get(f"{base}/import/dedup/groups", headers=organizer).json()
    client.post(
        f"{base}/import/dedup/decide",
        json={"key": groups[0]["key"], "accept": True},
        headers=organizer,
    )
    return client.get(f"{base}/sheet", headers=organizer).json()["rows"]


def test_an_import_driven_through_v1_reads_as_the_consoles(client, auth_headers, models):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    manual_tournament(client, organizer, token, "api")
    manual_tournament(client, organizer, token, "web")

    through_v1 = _through_v1(client, token, "api")
    through_console = _through_the_console(client, organizer, "web")

    assert _projection(through_v1) == _projection(through_console)
    assert sum(1 for row in through_v1 if row.get("_merged_into")) == 1


def test_issuing_is_previewed_and_run(client, auth_headers, models):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    manual_tournament(client, organizer, token, "cup")
    _through_v1(client, token, "cup")

    preview = client.get(f"{V1}/tournaments/cup/import/issue", headers=token)
    issued = client.post(f"{V1}/tournaments/cup/import/issue", headers=token)
    again = client.post(f"{V1}/tournaments/cup/import/issue", headers=token)

    assert preview.json() == {"pending_rows": 2, "pending_dedup": 0, "skipped": []}
    assert issued.json() == {"issued": 2, "already": 0, "skipped": []}
    assert again.json()["issued"] == 0
    status = client.get(f"{V1}/tournaments/cup/import/status", headers=token).json()
    assert status["batch"]["filename"] == "regs.csv"
    assert status["total"] == {"rows": 3, "files": 1}


def test_a_draft_refuses_an_import_with_the_consoles_code(client, auth_headers, models):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    create(client, token)
    client.patch(f"{V1}/tournaments/cup/mode", json={"mode": "manual"}, headers=token)

    through_v1 = client.post(
        f"{V1}/tournaments/cup/import",
        files={"file": ("regs.csv", CSV.encode(), "text/csv")},
        headers=token,
    )
    through_console = client.post(
        "/api/tournaments/cup/import",
        files={"file": ("regs.csv", CSV.encode(), "text/csv")},
        headers=organizer,
    )

    assert through_v1.status_code == through_console.status_code == 409
    assert codes(through_v1) == [through_console.json()["detail"]["code"]] == ["not_published"]


def test_an_unknown_operation_is_not_found(client, auth_headers, models):
    organizer = auth_headers()
    token = v1_token(client, organizer)
    manual_tournament(client, organizer, token, "cup")

    listed = client.get(f"{V1}/tournaments/cup/operations", headers=token)
    missing = client.get(f"{V1}/tournaments/cup/operations/999", headers=token)

    assert listed.json() == {"running": None, "concluded": []}
    assert (missing.status_code, codes(missing)) == (404, ["operation_not_found"])


def test_a_running_operation_refuses_a_second(client, auth_headers, models, engine):
    """`operation_running` reaches v1 with the kind in its params."""
    from datetime import UTC, datetime

    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.models import Fencer, Operation, OperationKind, OperationStatus, Tournament

    organizer = auth_headers()
    token = v1_token(client, organizer)
    manual_tournament(client, organizer, token, "cup")
    with Session(engine) as session:
        tournament = session.scalars(select(Tournament)).one()
        session.add(
            Operation(
                tournament_id=tournament.id,
                kind=OperationKind.MATCH,
                status=OperationStatus.RUNNING,
                total=1,
                done=0,
                started_at=datetime.now(UTC),
                started_by=session.scalars(select(Fencer.id)).first(),
            )
        )
        session.commit()

    refused = client.post(f"{V1}/tournaments/cup/import/dedup", headers=token)
    running = client.get(f"{V1}/tournaments/cup/operations", headers=token).json()["running"]

    assert refused.status_code == 409
    assert codes(refused) == ["operation_running"]
    assert refused.json()["errors"][0]["params"] == {"kind": "match"}
    assert running["kind"] == "match"
    one = client.get(f"{V1}/tournaments/cup/operations/{running['id']}", headers=token).json()
    assert (one["status"], one["finished_at"]) == ("running", None)
