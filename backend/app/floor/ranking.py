"""The ranking after the pools, for the `ranking` tab and for its print (spec
floor-pools, The ranking tab lists who has finished and The ranking prints for
the wall; designs print-pool-ranking D1, D7 and rank-only-who-has-finished)."""

from collections.abc import Mapping, Sequence, Set
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import FieldValidationError
from app.floor import bracket, people, poolbouts, sheets
from app.floor.engine.bracket import TeamFigure
from app.floor.engine.structure import advancing
from app.floor.models import FloorFormat
from app.floor.pools import Refused, stopped
from app.floor.roster import FloorDiscipline, Roster


@dataclass(frozen=True)
class Overall:
    """A discipline's own pools as they stand."""

    # the pools' tables, the ranking of who has finished, and the warnings
    standings: dict[str, list[dict[str, object]]]
    # who does not continue: persons' keys, and teams'
    gone: set[str]
    # a team discipline's present teams, and the order that seeds them: only
    # teams with enough ranked members
    present: list[people.Entrant]
    teams: list[TeamFigure]
    # how many of those who continue advance, ranked yet or not, and the most
    # that can; teams in a team discipline
    advance: int
    most: int
    # who is not ranked yet: a bout of theirs is waited for, or of too many of
    # the team's members
    waiting: list[str]
    waiting_teams: list[str]

    @property
    def ranked(self) -> list[str]:
        """The fencers' keys, best first."""
        return [str(row["key"]) for row in self.standings["ranking"]]


def _places(ranked: Sequence[str]) -> dict[str, int]:
    return {key: at for at, key in enumerate(ranked, start=1)}


def overall(session: Session, tid: int, roster: Roster, discipline: FloorDiscipline) -> Overall:
    standings = poolbouts.standings(session, tid, discipline.id)
    gone = stopped(session, tid, discipline.id)
    awaited = poolbouts.awaited(session, tid, discipline.id)
    everyone = [str(row["key"]) for row in standings["ranking"]]
    ranked = [key for key in everyone if key not in awaited]
    standings["ranking"] = [row for row in standings["ranking"] if row["key"] not in awaited]
    present: list[people.Entrant] = []
    teams: list[TeamFigure] = []
    waiting_teams: list[str] = []
    entrants = everyone
    if discipline.kind == "team":
        present = people.entrants(session, tid, roster, discipline)
        teams = bracket.team_order(discipline, present, _places(ranked), gone)
        # the teams there will be once everyone has finished
        entrants = [t.key for t in bracket.team_order(discipline, present, _places(everyone), gone)]
        listed = {t.key for t in teams}
        waiting_teams = sorted(key for key in entrants if key not in listed)
    continuing = sum(key not in gone for key in entrants)
    return Overall(
        standings=standings,
        gone=gone,
        present=present,
        teams=teams,
        advance=bracket.advance_count(session, discipline, continuing),
        most=advancing(continuing, None),
        waiting=sorted(key for key in everyone if key in awaited),
        waiting_teams=waiting_teams,
    )


@dataclass(frozen=True)
class Taken:
    """A discipline that takes the pools over, by its own order."""

    discipline: FloorDiscipline
    # its entrants' keys, best first; who stopped is last
    order: list[str]
    advance: int
    most: int


def taken(
    session: Session,
    tid: int,
    roster: Roster,
    source: FloorDiscipline,
    own: Overall,
    disciplines: Sequence[FloorDiscipline],
) -> list[Taken]:
    """Those of `disciplines` that take the source's pools over, as the print
    lists them; one nobody is entered in is left out."""
    out: list[Taken] = []
    for target in disciplines:
        if bracket.source_of(session, target.id) != source.id:
            continue
        seeded, _ = bracket.seeded(session, tid, roster, target, _places(own.ranked))
        if not seeded:
            continue
        # who stopped seeds nobody's bracket, so the line stands above them
        order = sorted(seeded, key=lambda key: key in own.gone)
        continuing = sum(key not in own.gone for key in order)
        out.append(
            Taken(
                discipline=target,
                order=order,
                advance=bracket.advance_count(session, target, continuing),
                most=advancing(continuing, None),
            )
        )
    return out


def set_advance(
    session: Session,
    tid: int,
    roster: Roster,
    discipline: FloorDiscipline,
    disciplines: Sequence[FloorDiscipline],
    count: int,
) -> None:
    """How many advance, written into the discipline's format, while the pools
    that seed it are open: its own, or those it takes over (spec floor-pools,
    How many advance can be changed until the pools are closed)."""
    source_id = bracket.source_of(session, discipline.id)
    source = next((d for d in disciplines if d.id == source_id), discipline)
    state = poolbouts.state(session, tid, source.id)
    if state == "waiting":
        raise Refused("draw_not_announced")
    if state == "closed":
        raise Refused("pools_closed")
    own = overall(session, tid, roster, source)
    if source.id == discipline.id:
        most = own.most
    else:
        targets = taken(session, tid, roster, source, own, [discipline])
        most = targets[0].most if targets else 0
    if count > most:
        raise FieldValidationError(
            [{"field": "advance", "code": "out_of_range", "params": {"max": most}}]
        )
    fmt = session.scalar(select(FloorFormat).where(FloorFormat.discipline_id == discipline.id))
    if fmt is None:
        raise Refused("format_not_found")
    fmt.advance = count
    session.flush()


# ------------------------------------------------------------ the print


def sections(
    session: Session,
    tid: int,
    roster: Roster,
    discipline: FloorDiscipline,
    disciplines: Sequence[FloorDiscipline],
) -> list[sheets.RankingSection]:
    """What the print states: the discipline's ranking, a team discipline's
    teams before their members, then each of `disciplines` that takes its pools
    over, by its own order. Refused while a bout waits for its result, and for
    a discipline that itself takes over."""
    if bracket.source_of(session, discipline.id) is not None:
        raise Refused("taken_over")
    if poolbouts.state(session, tid, discipline.id) not in ("complete", "closed"):
        raise Refused("pools_incomplete")
    own = overall(session, tid, roster, discipline)
    persons = people.persons(session, tid, roster)
    printer = _Printer(
        persons={key: (p.name, p.club) for key, p in persons.items()},
        stats={str(row["key"]): row for row in own.standings["ranking"]},
        places=_places(own.ranked),
        gone=own.gone,
    )
    out: list[sheets.RankingSection] = []
    if discipline.kind == "team":
        order = [t.key for t in own.teams]
        out.append(printer.teams(discipline, own.present, order, own.advance))
        out.append(
            printer.fencers(discipline, own.ranked, None, title="pool results, team members")
        )
    else:
        out.append(printer.fencers(discipline, own.ranked, own.advance))
    for target in taken(session, tid, roster, discipline, own, disciplines):
        order, advance = target.order, target.advance
        if target.discipline.kind == "team":
            entrants = people.entrants(session, tid, roster, target.discipline)
            out.append(
                printer.teams(target.discipline, entrants, order, advance, source=discipline.name)
            )
        else:
            out.append(printer.fencers(target.discipline, order, advance, source=discipline.name))
    return out


@dataclass(frozen=True)
class _Printer:
    """One set of pools, read by every discipline it ranks."""

    # name and club
    persons: Mapping[str, tuple[str, str | None]]
    stats: Mapping[str, Mapping[str, object]]
    places: Mapping[str, int]
    gone: Set[str]

    def _person(self, key: str) -> tuple[str, str | None]:
        return self.persons.get(key, (key, None))

    def fencers(
        self,
        discipline: FloorDiscipline,
        order: Sequence[str],
        advance: int | None,
        *,
        title: str = "pool results",
        source: str | None = None,
    ) -> sheets.RankingSection:
        rows: list[sheets.RankedFencer] = []
        for key in order:
            name, club = self._person(key)
            stats = self.stats.get(key)
            rows.append(
                sheets.RankedFencer(
                    name=name,
                    club=club,
                    stopped=key in self.gone,
                    figures=None
                    if stats is None
                    else sheets.Figures(
                        **{of: int(str(stats[of])) for of in ("v", "m", "ts", "tr")}
                    ),
                )
            )
        return sheets.RankingSection(discipline.name, title, source, advance, fencers=rows)

    def teams(
        self,
        discipline: FloorDiscipline,
        entrants: Sequence[people.Entrant],
        order: Sequence[str],
        advance: int,
        *,
        source: str | None = None,
    ) -> sheets.RankingSection:
        by_key = {team.key: team for team in entrants}
        figures = {
            f.key: f for f in bracket.team_order(discipline, entrants, self.places, self.gone)
        }
        rows: list[sheets.RankedTeam] = []
        for key in order:
            team, figure = by_key[key], figures.get(key)
            placed = sorted((self.places[m], m) for m in team.members if m in self.places)
            # those the figure was computed from; a team too short for one
            # states whom it has
            counted = placed if figure is None else placed[: len(figure.places)]
            rows.append(
                sheets.RankedTeam(
                    name=team.name,
                    figure=None if figure is None else figure.figure,
                    members=[(place, self._person(m)[0]) for place, m in counted],
                    stopped=key in self.gone,
                )
            )
        return sheets.RankingSection(discipline.name, "pool results", source, advance, teams=rows)
