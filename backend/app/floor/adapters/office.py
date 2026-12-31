"""The floor's one door into the office (spec floor-roster; design
add-floor-boundary D1, D6).

The only floor file that imports office modules. It builds the port in
`app.floor.roster` from the same replay the public roster reads, narrowed by the
same public steps `entrants.rosters()` takes, so the floor's seated entrants are
the public roster's. It reads and never writes.

It also hands `api.py` the request dependencies that resolve a tournament from
its slug, so that the router names no office module, and the language model and
the rate limiter, which the photo of a pool sheet needs (design
read-sheet-photo). And it hands over the office's rule for the face a
tournament's prints are set in (design print-floor-in-owner-face D1).
"""

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import entrants, exporttables, hr_sync, rules, setup, sheet
from app.availability import live_registration
from app.floor.roster import FloorDiscipline, IndividualEntry, Person, Roster, TeamEntry
from app.floor.setup import Tournament as SetupTournament
from app.hr_index import country_code
from app.list_counts import same_person
from app.llm import get_model, llm_configured
from app.models import DisciplineKind, Fencer, Registration, Tournament
from app.ratelimit import limiter
from app.routers.tournaments import (
    FencerDep,
    OptionalFencerDep,
    SessionDep,
    TournamentDep,
    require_public,
)
from app.rules import Row
from app.typstprint import PrintFace, face_for

# the fetch the floor's ratings refresh reads through (design floor-data-sheet D4)
HRFetcher = hr_sync.HRFetcher
get_hr_fetcher = hr_sync.get_hr_fetcher

__all__ = [
    "FencerDep",
    "HRFetcher",
    "fetch_discipline_ratings",
    "get_hr_fetcher",
    "get_model",
    "SessionDep",
    "Tournament",
    "TournamentDep",
    "has_floor",
    "limiter",
    "llm_configured",
    "nationality_code",
    "OptionalFencerDep",
    "PrintFace",
    "face_for",
    "person_key_for",
    "require_public",
    "roster",
    "setup_facts",
    "tournament_by_id",
]


def _individual(person: str, slug: str, row: Row) -> IndividualEntry:
    return IndividualEntry(
        person=person,
        discipline=slug,
        rating=(row.get("ratings") or {}).get(slug),
        rank=(row.get("ranks") or {}).get(slug),
        # the registration's settled state, as the replay states it (design D4)
        paid=bool(row.get("paid")),
    )


def _confirmed_hr_id(row: Row) -> int | None:
    """The identifier the row's own record holds. A proposal from the matcher
    is not one: the office's public count reads only stored identifiers."""
    return row.get("hr_id") if row.get("match_verdict") == "confirmed" else None


def _member_number(key: str) -> int:
    return int(key.removeprefix("mem:"))


def _same(a: Row, b: Row) -> bool:
    return same_person(a["name"], _confirmed_hr_id(a), b["name"], _confirmed_hr_id(b))


def _anchors(
    registered: dict[str, Row], members: dict[str, Row], team_of: dict[str, int]
) -> dict[str, str]:
    """Each row id to the row id of the person it is (spec floor-roster; design
    add-floor-console D8).

    A member row joins a person by the office's own rule (`same_person`): the
    same stored identifier, or, where either has none, the same folded name.
    Registration-backed rows are never joined to each other, and two members of
    one team never become one person. Persons are tried in anchor order —
    registration-backed rows first, then member-only persons by lowest member
    id — and a member joins the first whose every row it is the same person as,
    so no person ends up holding two different identifiers."""
    groups: list[list[str]] = [[key] for key in registered]
    rows = {**registered, **members}
    for key in sorted(members, key=_member_number):
        row = members[key]
        team = team_of[key]
        for group in groups:
            if any(team_of.get(other) == team for other in group):
                continue
            if all(_same(row, rows[other]) for other in group):
                group.append(key)
                break
        else:
            groups.append([key])
    return {key: group[0] for group in groups for key in group}


def _disciplines(tournament: Tournament) -> tuple[FloorDiscipline, ...]:
    return tuple(
        FloorDiscipline(
            id=discipline.id,
            slug=discipline.slug,
            name=discipline.name,
            kind="team" if discipline.kind is DisciplineKind.TEAM else "individual",
            weapon=discipline.weapon,
            team_min=discipline.team_min,
            team_max=discipline.team_max,
        )
        for discipline in tournament.disciplines
    )


def has_floor(tournament: Tournament) -> bool:
    """A discipline-less event has no tournament day (spec floor-console)."""
    return not tournament.is_event


def tournament_by_id(session: Session, tid: int) -> Tournament | None:
    """The tournament a floor row belongs to, for a request that names none."""
    return session.get(Tournament, tid)


def setup_facts(tournament: Tournament) -> SetupTournament:
    """What floor Setup reads of the tournament, without a replay."""
    return SetupTournament(
        id=tournament.id,
        date=tournament.date,
        disciplines=_disciplines(tournament),
        timezone=setup.zone_for(tournament).key,
    )


def person_key_for(session: Session, tournament: Tournament, fencer: Fencer) -> str | None:
    """The floor person a signed-in fencer is: their live registration's
    replay row id, which the roster issues as the person's key (design
    add-floor-results D2). It builds no entrant answer."""
    registration = session.scalar(
        select(Registration).where(
            Registration.tournament_id == tournament.id,
            Registration.fencer_id == fencer.id,
            live_registration(),
        )
    )
    if registration is None:
        return None
    return registration.source_row_id or f"reg:{registration.id}"


def nationality_code(text: str | None) -> str | None:
    """A nationality in the one vocabulary the office's Export draws: the
    alpha-2 code where the text names a country, the text itself where it does
    not. The office keeps whatever was written — a HEMA Ratings profile says
    "Czech Republic" — and codes it only where it is drawn, so the floor's
    sheet codes it on the way in."""
    return country_code(text) or text


def fetch_discipline_ratings(
    tournament: Tournament, discipline_id: int, hr_ids: list[int], fetcher: HRFetcher
) -> dict[int, tuple[float | None, int | None]] | None:
    """The current HEMA Ratings figures of the given fighters in one
    discipline's category, fetched by the office's own code and stored nowhere
    in the office (spec floor-data, The ratings are refreshed for one
    discipline). None where the source is refused as drifted."""
    discipline = next((d for d in tournament.disciplines if d.id == discipline_id), None)
    if discipline is None:
        raise LookupError(f"discipline {discipline_id} is not the tournament's")
    code = discipline.taxonomy_code
    try:
        outcome = hr_sync.fetch_ratings(tournament, fetcher, hr_ids, [code])
    except httpx.HTTPError, RuntimeError:
        # the source unreachable or answering an error: the sheet keeps its
        # figures and the panel says the fetch failed
        return None
    if outcome.rejected is not None:
        return None
    return {r.hr_id: (r.rating, r.rank) for r in outcome.ratings if r.discipline_code == code}


def roster(session: Session, tournament: Tournament) -> Roster:
    """The tournament's seated entrants, per discipline, as the floor knows them."""
    replayed, _ = rules.replay(
        sheet.base_rows(session, tournament),
        rules.active_rules(session, tournament),
        sheet.rating_lookup(session, tournament),
    )
    rows = list(replayed.values())
    live = entrants.live_registration_ids(session, tournament)
    removed = entrants.removed_registration_ids(session, tournament)

    disciplines = _disciplines(tournament)
    # row id → the row as the public individual roster reads it (HEMA Ratings'
    # club and nationality first), for every row holding a seated entry
    registered: dict[str, Row] = {}
    individuals: list[tuple[str, str, Row]] = []
    for discipline in tournament.disciplines:
        if discipline.kind is DisciplineKind.TEAM:
            continue
        tab = exporttables.Tab(kind=exporttables.DISCIPLINE, key=discipline.slug, label="")
        for row in exporttables.table_rows(rows, tab):
            if row.get("registration_id") in live and discipline.slug in (
                row.get("disciplines") or []
            ):
                registered[row["id"]] = row
                individuals.append((row["id"], discipline.slug, row))

    # seated teams of live registrations, less those whose entering row the
    # organizer took out of the table, as the public roster leaves them out
    teams = [
        entry
        for entry in exporttables.team_entries(session, tournament)
        if entry.waitlist_position is None and entry.registration_id not in removed
    ]
    # a member as the public team roster reads it: the replayed row as it stands
    members: dict[str, Row] = {}
    team_of: dict[str, int] = {}
    for entry in teams:
        for key in entry.member_row_ids:
            row = replayed.get(key)
            if row is None:
                # `base_rows` projects every member of a live registration's team
                raise LookupError(f"team member row {key} is missing from the replay")
            members[key] = row
            team_of[key] = entry.team_id

    anchor = _anchors(registered, members, team_of)
    joined: dict[str, list[Row]] = {}
    for key, target in anchor.items():
        rows_of = joined.setdefault(target, [])
        row = registered.get(key) or members[key]
        # the anchor's own row first
        rows_of.insert(0 if key == target else len(rows_of), row)
    persons: dict[str, Person] = {}
    for key in sorted(joined):
        row = joined[key][0]
        persons[key] = Person(
            key=key,
            name=row["name"],
            club=row.get("club"),
            nationality=nationality_code(row.get("nationality")),
            hr_id=row.get("hr_id"),
        )

    return Roster(
        date=tournament.date,
        timezone=setup.zone_for(tournament).key,
        disciplines=disciplines,
        persons=tuple(persons.values()),
        individuals=tuple(_individual(anchor[key], slug, row) for key, slug, row in individuals),
        teams=tuple(
            TeamEntry(
                key=f"team:{entry.team_id}",
                discipline=entry.discipline,
                name=entry.name,
                members=tuple(anchor[key] for key in entry.member_row_ids),
                paid=entry.paid,
                # the member rows' own figures for the team discipline, as the
                # office's team tab states them (spec floor-roster)
                ratings=tuple(
                    (
                        (members[key].get("ratings") or {}).get(entry.discipline),
                        (members[key].get("ranks") or {}).get(entry.discipline),
                    )
                    for key in entry.member_row_ids
                ),
            )
            for entry in teams
        ),
    )
