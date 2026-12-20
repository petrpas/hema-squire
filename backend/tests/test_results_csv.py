"""The results CSV's writer: a team discipline's rows, and cells a spreadsheet
would read as formulas (spec board-publication, The published results are
also one CSV per tournament; design add-results-csv D7, D8)."""

import csv
import datetime
import io

from app.board.resultscsv import results_csv
from app.board.schemas import ResultDisciplineOut, ResultEntryOut, ResultsOut
from app.models import Discipline, Tournament


def tournament(*disciplines: Discipline) -> Tournament:
    return Tournament(
        slug="cup",
        display_name="Cup",
        city="Brno",
        date=datetime.date(2099, 12, 5),
        disciplines=list(disciplines),
    )


def entry(place: int, name: str, **fields) -> ResultEntryOut:
    return ResultEntryOut(
        place=place,
        name=name,
        club=fields.get("club"),
        nationality=fields.get("nationality"),
        country=fields.get("country"),
        hr_id=fields.get("hr_id"),
        members=fields.get("members"),
    )


def rows(data: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(data.decode("utf-8-sig")), delimiter=";"))[1:]


def test_a_team_is_one_row_and_its_members_none():
    members = [{"name": f"Člen {i}", "club": "Draci", "nationality": "CZ"} for i in range(3)]
    teams = ResultDisciplineOut(
        slug="TLS",
        name="Týmy",
        team=True,
        standing=[
            entry(1, "Draci", club="Draci", members=members),
            entry(2, "Rytíři", members=members),
        ],
    )
    data = results_csv(
        tournament(Discipline(slug="TLS", weapon="LS", gender="W", material="Plastic")),
        ResultsOut(disciplines=[teams]),
    )
    assert [(r[7], r[8], r[9], r[11]) for r in rows(data)] == [
        ("1", "Draci", "Draci", ""),
        ("2", "Rytíři", "", ""),
    ]
    assert rows(data)[0][5:7] == ["Women", "Plastic"]


def test_a_formula_is_written_as_text():
    standing = ResultDisciplineOut(
        slug="LS",
        name="Meč",
        team=False,
        standing=[
            entry(1, '=HYPERLINK("x")', club="+Klub", nationality="Bohemia", hr_id=12),
            entry(2, "Jan Novák", club="@home"),
        ],
    )
    data = results_csv(
        tournament(Discipline(slug="LS", weapon="LS", gender="", material="")),
        ResultsOut(disciplines=[standing]),
    )
    first, second = rows(data)
    assert (first[8], first[9], first[10], first[11]) == (
        '\'=HYPERLINK("x")',
        "'+Klub",
        "Bohemia",
        "12",
    )
    assert (second[8], second[9]) == ("Jan Novák", "'@home")
