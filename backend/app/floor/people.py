"""Who the floor works with (design add-floor-checkin D1, D2).

The one place persons and entrants are read above the roster port:
`persons` merges the port's persons with the floor's own floor-only persons,
and `entrants` answers a discipline's entrants live before its check-in
closes and from its snapshot after. No consumer cares where a person came
from; this is also the seam a second roster adapter will use.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.floor.models import (
    FloorArrival,
    FloorLineup,
    FloorLocalPerson,
    FloorSnapshot,
    FloorSnapshotEntrant,
    FloorWithdrawal,
)
from app.floor.roster import FloorDiscipline, Person, Roster, TeamEntry

LOCAL = "local:"


@dataclass(frozen=True)
class Member:
    """A person a team fields, with their own figures in its discipline."""

    key: str
    name: str
    club: str | None
    nationality: str | None
    hr_id: int | None
    rating: float | None
    rank: int | None


@dataclass(frozen=True)
class Entrant:
    """One entrant of a discipline: a person, or a team with its members."""

    key: str
    kind: Literal["person", "team"]
    name: str
    club: str | None
    nationality: str | None
    hr_id: int | None
    rating: float | None
    rank: int | None
    paid: bool
    # a team's members, person keys in lineup order
    members: tuple[str, ...] = ()
    # the same members with their figures; empty for a snapshot taken before
    # they were kept (design draw-teams-apart D5)
    lineup: tuple[Member, ...] = ()
    # of a person fencing a team discipline's pools: the team that fields them
    team: str | None = None


def entry_key(person: str, discipline: int) -> str:
    return f"{person}@{discipline}"


def local_person(row: FloorLocalPerson) -> Person:
    return Person(
        key=f"{LOCAL}{row.id}",
        name=row.name,
        club=row.club,
        nationality=row.nationality,
        hr_id=row.hr_id,
    )


def persons(session: Session, tid: int, roster: Roster) -> dict[str, Person]:
    found = {person.key: person for person in roster.persons}
    for local in session.scalars(
        select(FloorLocalPerson).where(FloorLocalPerson.tournament_id == tid)
    ):
        person = local_person(local)
        found.setdefault(person.key, person)
    return found


def seeding_key(rating: float | None, rank: int | None, key: str) -> tuple[float, int, str]:
    """The order rated entrants seed in: rating descending, rank breaking a
    tie (spec floor-draw). The draw and the Data sheet both read it (design
    floor-data-sheet D8)."""
    return (-(rating or 0.0), rank if rank is not None else 10**9, key)


def lineups(session: Session, tid: int) -> dict[str, tuple[str, ...]]:
    """Each team's stated lineup; a team absent fields its roster members."""
    out: dict[str, list[str]] = {}
    for row in session.scalars(
        select(FloorLineup).where(FloorLineup.tournament_id == tid).order_by(FloorLineup.ordinal)
    ):
        out.setdefault(row.team_key, []).append(row.person_key)
    return {team: tuple(keys) for team, keys in out.items()}


def lineup_of(team: TeamEntry, stated: dict[str, tuple[str, ...]]) -> tuple[str, ...]:
    return stated.get(team.key, team.members)


def fielded(
    keys: Iterable[str],
    persons: Mapping[str, Person],
    figures: Mapping[str, tuple[float | None, int | None]],
) -> tuple[Member, ...]:
    """The named persons as team members, each with their own figures."""
    out: list[Member] = []
    for key in keys:
        person = persons.get(key)
        rating, rank = figures.get(key, (None, None))
        out.append(
            Member(
                key=key,
                name=person.name if person is not None else key,
                club=person.club if person is not None else None,
                nationality=person.nationality if person is not None else None,
                hr_id=person.hr_id if person is not None else None,
                rating=rating,
                rank=rank,
            )
        )
    return tuple(out)


def withdrawn(session: Session, tid: int) -> set[str]:
    return set(
        session.scalars(
            select(FloorWithdrawal.entry_key).where(FloorWithdrawal.tournament_id == tid)
        )
    )


def arrived(session: Session, tid: int) -> set[str]:
    return set(
        session.scalars(select(FloorArrival.person_key).where(FloorArrival.tournament_id == tid))
    )


def snapshot(session: Session, tid: int, discipline: int) -> FloorSnapshot | None:
    return session.scalar(
        select(FloorSnapshot).where(
            FloorSnapshot.tournament_id == tid, FloorSnapshot.discipline_id == discipline
        )
    )


def live(session: Session, tid: int, roster: Roster, discipline: FloorDiscipline) -> list[Entrant]:
    """The discipline's entrants as the roster states them now, less the
    withdrawn; a team with its day's lineup."""
    people = persons(session, tid, roster)
    gone = withdrawn(session, tid)
    if discipline.kind == "team":
        stated = lineups(session, tid)
        return [
            Entrant(
                key=team.key,
                kind="team",
                name=team.name,
                club=None,
                nationality=None,
                hr_id=None,
                rating=None,
                rank=None,
                paid=team.paid,
                members=lineup_of(team, stated),
                lineup=fielded(lineup_of(team, stated), people, team.figures()),
            )
            for team in roster.teams
            if team.discipline == discipline.slug and team.key not in gone
        ]
    out: list[Entrant] = []
    for entry in roster.individuals:
        if entry.discipline != discipline.slug:
            continue
        if entry_key(entry.person, discipline.id) in gone:
            continue
        person = people[entry.person]
        out.append(
            Entrant(
                key=person.key,
                kind="person",
                name=person.name,
                club=person.club,
                nationality=person.nationality,
                hr_id=person.hr_id,
                rating=entry.rating,
                rank=entry.rank,
                paid=entry.paid,
            )
        )
    return out


def fencing_persons(
    session: Session, tid: int, roster: Roster, disciplines: Iterable[FloorDiscipline]
) -> set[str]:
    """The persons who fence in the disciplines, each once however many they
    enter: an individual discipline's entrants and a team discipline's
    members, read as the planner reads N (spec floor-day-skeleton, Weapon
    check by headcount; design tune-floor-timing D6)."""
    found: set[str] = set()
    for discipline in disciplines:
        for entrant in entrants(session, tid, roster, discipline):
            found.update(entrant.members if entrant.kind == "team" else (entrant.key,))
    return found


def present(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline
) -> list[Entrant]:
    """Those who would fence if check-in closed now: arrived and not
    withdrawn; a team with at least its minimum of arrived lineup members,
    fielding the arrived ones."""
    here = arrived(session, tid)
    found = live(session, tid, roster, discipline)
    if discipline.kind != "team":
        return [e for e in found if e.key in here]
    least = discipline.team_min or 1
    out: list[Entrant] = []
    for team in found:
        members = tuple(key for key in team.members if key in here)
        if len(members) >= least:
            lineup = tuple(member for member in team.lineup if member.key in here)
            out.append(replace(team, members=members, lineup=lineup))
    return out


def entrants(
    session: Session, tid: int, roster: Roster, discipline: FloorDiscipline
) -> list[Entrant]:
    """The discipline's entrants: live before its check-in closes, its
    snapshot after."""
    closed = snapshot(session, tid, discipline.id)
    if closed is None:
        return live(session, tid, roster, discipline)
    return [
        Entrant(
            key=row.entrant_key,
            kind="team" if row.kind == "team" else "person",
            name=row.name,
            club=row.club,
            nationality=row.nationality,
            hr_id=row.hr_id,
            rating=row.rating,
            rank=row.rank,
            # the snapshot keeps who fences, not who paid
            paid=True,
            members=tuple(row.members),
            lineup=tuple(Member(**member) for member in row.lineup),
        )
        for row in session.scalars(
            select(FloorSnapshotEntrant)
            .where(FloorSnapshotEntrant.snapshot_id == closed.id)
            .order_by(FloorSnapshotEntrant.id)
        )
    ]
