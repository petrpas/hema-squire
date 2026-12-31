"""The pools' HTTP surface (specs floor-draw, floor-pools).

Every endpoint stands behind the console gate, and writes are refused on a
draft.
"""

from datetime import UTC, datetime
from typing import Annotated, Self
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from sqlalchemy import select

from app.auth import require_console_access, require_published
from app.errors import FieldValueError
from app.floor import (
    bracket,
    officiating,
    people,
    planning,
    poolbouts,
    pools,
    ranking,
    readings,
    results,
    sheetkey,
    sheets,
)
from app.floor.adapters.office import (
    FencerDep,
    SessionDep,
    TournamentDep,
    face_for,
    has_floor,
    llm_configured,
    setup_facts,
)
from app.floor.datasheet import roster
from app.floor.engine.structure import MAX_ADVANCING
from app.floor.models import FloorDraw, FloorFormat
from app.floor.roster import FloorDiscipline, Roster
from app.floor.schemas import RowId
from app.floor.setup import read_pistes, team_total

router = APIRouter(prefix="/api/tournaments", tags=["floor"])

Score = Annotated[int, Field(ge=0, le=99)]
# a team match of five on five at 5 points a bout goes to 125
EliminationScore = Annotated[int, Field(ge=0, le=999)]
EntrantKey = Annotated[str, StringConstraints(min_length=1, max_length=80)]
ReadingToken = Annotated[str, StringConstraints(min_length=1, max_length=32)]
Outcome = Annotated[str, StringConstraints(pattern="^(win|loss|draw|no)$")]
Note = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)]
# the version read; a stale one is refused
Version = Annotated[int, Field(ge=0, le=1_000_000)]


class ResultIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    score_a: Score
    score_b: Score
    outcome_a: Outcome
    outcome_b: Outcome
    note: Note | None = None
    version: Version


class EliminationResultIn(BaseModel):
    """An elimination bout's result: the outcomes say who won, the score is
    optional (spec floor-bracket, Elimination bouts advance their winner)."""

    model_config = ConfigDict(extra="forbid")

    # both, or neither
    score_a: EliminationScore | None = None
    score_b: EliminationScore | None = None
    outcome_a: Outcome
    outcome_b: Outcome
    note: Note | None = None
    version: Version

    @model_validator(mode="after")
    def _both_scores_or_none(self) -> Self:
        if (self.score_a is None) != (self.score_b is None):
            raise FieldValueError("score_a" if self.score_a is None else "score_b", "required")
        return self


class SheetBoutIn(ResultIn):
    id: RowId


class SheetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    bouts: list[SheetBoutIn]
    # the token of the photo's reading this save confirms (spec
    # floor-sheet-photo)
    reading: ReadingToken | None = None


class AdvanceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    advance: Annotated[int, Field(ge=2, le=MAX_ADVANCING)]


class SwapIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    a: Annotated[str, StringConstraints(min_length=1, max_length=80)]
    b: Annotated[str, StringConstraints(min_length=1, max_length=80)]


class SwapPoolsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # the two pools' numbers
    a: RowId
    b: RowId


def _discipline(tournament: TournamentDep, discipline_id: int) -> FloorDiscipline:
    if not has_floor(tournament):
        raise HTTPException(status_code=404, detail="floor_not_found")
    found = next((d for d in setup_facts(tournament).disciplines if d.id == discipline_id), None)
    if found is None:
        raise HTTPException(status_code=404, detail="discipline_not_found")
    return found


def _refused(error: pools.Refused) -> HTTPException:
    if error.detail is not None:
        return HTTPException(status_code=409, detail={"reason": error.code, "items": error.detail})
    status = 404 if error.code.endswith("_not_found") else 409
    return HTTPException(status_code=status, detail=error.code)


def _result(data: ResultIn) -> poolbouts.Result:
    return poolbouts.Result(
        score_a=data.score_a,
        score_b=data.score_b,
        outcome_a=data.outcome_a,
        outcome_b=data.outcome_b,
        note=data.note,
    )


@router.get("/{slug}/floor/pools/{discipline_id}")
def floor_pools(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> dict[str, object]:
    """The discipline's draw or pools in their state, with standings and
    warnings."""
    require_console_access(session, tournament, fencer)
    discipline = _discipline(tournament, discipline_id)
    tid = tournament.id
    found = roster(session, tournament)
    names = {k: p.name for k, p in people.persons(session, tid, found).items()}
    draw = pools.draw_of(session, tid, discipline.id)
    out: dict[str, object] = {
        "state": poolbouts.state(session, tid, discipline.id),
        "checkin_closed": people.snapshot(session, tid, discipline.id) is not None,
        "names": names,
        "draw": None,
    }
    if draw is None:
        return out
    bouts = pools.bouts_of(session, tid, discipline.id)
    members = pools.shown(session, tid, found, discipline, draw)
    warned = pools.together(session, tid, found, discipline, draw)
    read = readings.of(session, draw)
    now = datetime.now(UTC)
    out["draw"] = {
        "spread": planning.spread_json(warned) if warned is not None else None,
        "score": draw.score,
        "drawn_score": draw.drawn_score,
        "altered": pools.altered(session, draw),
        "announced_at": draw.announced_at,
        "closed_at": draw.closed_at,
        "pools": [
            {
                "number": pool.number,
                "wave": pool.wave,
                "piste_id": pool.piste_id,
                "planned_start": pool.planned_start,
                "members": members[pool.number],
                # what heads each fencer's column on the paper sheet
                "initials": sheets.initials(
                    [names.get(key, key) for key in (str(m["key"]) for m in members[pool.number])]
                ),
                "bouts": [
                    {
                        "id": b.id,
                        "ordinal": b.ordinal,
                        "a": b.a_key,
                        "b": b.b_key,
                        "score_a": b.score_a,
                        "score_b": b.score_b,
                        "outcome_a": b.outcome_a,
                        "outcome_b": b.outcome_b,
                        "note": b.note,
                        "recorded_by": b.recorded_by,
                        "version": b.version,
                    }
                    for b in bouts
                    if b.pool_id == pool.id
                ],
                # what a photo of the sheet gave, until it is confirmed
                "reading": readings.view(read.get(pool.id), now),
            }
            for pool in pools.pools_of(session, draw)
        ],
    }
    overall = ranking.overall(session, tid, found, discipline)
    out["standings"] = overall.standings
    out["stopped"] = sorted(overall.gone)
    if discipline.kind == "team":
        names.update({team.key: team.name for team in overall.present})
        lineups = {team.key: team.members for team in overall.present}
        out["teams"] = [
            {"key": t.key, "figure": t.figure, "places": t.places, "members": lineups[t.key]}
            for t in overall.teams
        ]
    out["advance"] = overall.advance
    out["most"] = overall.most
    # who else is seeded from these pools, in the order of the print
    out["taken_by"] = [
        {
            "discipline_id": target.discipline.id,
            "name": target.discipline.name,
            "advance": target.advance,
            "most": target.most,
            "total": len(target.order),
        }
        for target in ranking.taken(
            session, tid, found, discipline, overall, setup_facts(tournament).disciplines
        )
    ]
    # who the ranking does not list yet
    out["waiting"] = {"fencers": overall.waiting, "teams": overall.waiting_teams}
    return out


def _write(tournament: TournamentDep, discipline_id: int) -> FloorDiscipline:
    discipline = _discipline(tournament, discipline_id)
    require_published(tournament)
    return discipline


@router.post("/{slug}/floor/pools/{discipline_id}/draw", status_code=204)
def floor_draw(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """Draw, or draw again with a new random seed, before announcing."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        pools.make(session, tournament.id, roster(session, tournament), discipline)
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.post("/{slug}/floor/pools/{discipline_id}/swap", status_code=204)
def floor_swap(
    discipline_id: RowId,
    data: SwapIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> None:
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        pools.swap(session, tournament.id, roster(session, tournament), discipline, data.a, data.b)
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.post("/{slug}/floor/pools/{discipline_id}/swap-pools", status_code=204)
def floor_swap_pools(
    discipline_id: RowId,
    data: SwapPoolsIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> None:
    """Exchange the fencers of two pools; the places stay."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        pools.swap_pools(
            session, tournament.id, roster(session, tournament), discipline, data.a, data.b
        )
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.post("/{slug}/floor/pools/{discipline_id}/reset", status_code=204)
def floor_draw_reset(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """ "Vrátit výměny": the draw as it was drawn."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        pools.reset(session, tournament.id, discipline.id)
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.post("/{slug}/floor/pools/{discipline_id}/announce", status_code=204)
def floor_announce(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """ "Vyhlásit los": freezes the pools and pins them for the planner."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        pools.announce(session, tournament.id, discipline, fencer.id, datetime.now(UTC))
    except pools.Refused as error:
        raise _refused(error) from None
    # the draw reveals clubs and who fences where: officials are assigned again
    officiating.run(
        session, setup_facts(tournament), roster(session, tournament), datetime.now(UTC)
    )
    session.commit()


@router.get("/{slug}/floor/pools/{discipline_id}/reopen")
def floor_draw_reopen_preview(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> dict[str, list[str]]:
    require_console_access(session, tournament, fencer)
    discipline = _discipline(tournament, discipline_id)
    return pools.reopen_preview(session, tournament.id, discipline.id)


@router.post("/{slug}/floor/pools/{discipline_id}/reopen", status_code=204)
def floor_draw_reopen(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        pools.reopen(session, tournament.id, discipline.id)
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.put("/{slug}/floor/pools/bouts/{bout_id}", status_code=204)
def floor_record_bout(
    bout_id: RowId,
    data: ResultIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> None:
    """Record or correct one bout; a stale version answers 409."""
    require_console_access(session, tournament, fencer)
    if not has_floor(tournament):
        raise HTTPException(status_code=404, detail="floor_not_found")
    require_published(tournament)
    try:
        poolbouts.record(
            session,
            tournament.id,
            bout_id,
            _result(data),
            data.version,
            f"user:{fencer.id}",
            datetime.now(UTC),
        )
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.put("/{slug}/floor/pools/{discipline_id}/sheet", status_code=204)
def floor_transcribe(
    discipline_id: RowId,
    data: SheetIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> None:
    """A whole paper sheet at once: every bout or none. Naming a photo's
    reading confirms it, which the same save settles."""
    require_console_access(session, tournament, fencer)
    _write(tournament, discipline_id)
    now = datetime.now(UTC)
    try:
        if data.reading is not None:
            readings.settle(session, _draw(session, tournament, discipline_id), data.reading)
        for bout in data.bouts:
            poolbouts.record(
                session,
                tournament.id,
                bout.id,
                _result(bout),
                bout.version,
                f"user:{fencer.id}",
                now,
            )
    except pools.Refused as error:
        session.rollback()
        raise _refused(error) from None
    session.commit()


def _draw(session: SessionDep, tournament: TournamentDep, discipline_id: int) -> FloorDraw:
    draw = pools.draw_of(session, tournament.id, discipline_id)
    if draw is None:
        raise pools.Refused("no_draw")
    return draw


@router.delete("/{slug}/floor/pools/{discipline_id}/readings/{token}", status_code=204)
def floor_discard_reading(
    discipline_id: RowId,
    token: ReadingToken,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> None:
    """Throw away what was read from a photo; the results stay as they are."""
    require_console_access(session, tournament, fencer)
    _write(tournament, discipline_id)
    try:
        readings.discard(session, _draw(session, tournament, discipline_id), token)
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.put("/{slug}/floor/pools/{discipline_id}/stopped/{entrant_key}", status_code=204)
def floor_stop(
    discipline_id: RowId,
    entrant_key: EntrantKey,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> None:
    """ "Nepokračuje": a person or a team that has to stop."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        poolbouts.stop(
            session,
            tournament.id,
            roster(session, tournament),
            discipline,
            entrant_key,
            fencer.id,
            datetime.now(UTC),
        )
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.delete("/{slug}/floor/pools/{discipline_id}/stopped/{entrant_key}", status_code=204)
def floor_resume(
    discipline_id: RowId,
    entrant_key: EntrantKey,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> None:
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        poolbouts.resume(
            session, tournament.id, roster(session, tournament), discipline, entrant_key
        )
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.put("/{slug}/floor/pools/{discipline_id}/advance", status_code=204)
def floor_advance(
    discipline_id: RowId,
    data: AdvanceIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> None:
    """How many advance, until the pools are closed. It is the format's count,
    of a discipline that takes the pools over as well."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        ranking.set_advance(
            session,
            tournament.id,
            roster(session, tournament),
            discipline,
            setup_facts(tournament).disciplines,
            data.advance,
        )
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.post("/{slug}/floor/pools/{discipline_id}/close", status_code=204)
def floor_pools_close(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """ "Uzavřít skupiny": freezes the ranking that seeds the elimination."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        poolbouts.close(session, tournament.id, discipline.id, fencer.id, datetime.now(UTC))
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.post("/{slug}/floor/pools/{discipline_id}/reopen-pools", status_code=204)
def floor_pools_reopen(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        poolbouts.reopen(session, tournament.id, discipline.id)
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


def _format_of(session: SessionDep, discipline: FloorDiscipline) -> FloorFormat | None:
    return session.scalar(select(FloorFormat).where(FloorFormat.discipline_id == discipline.id))


def _pool_sheets(
    session: SessionDep, tournament: TournamentDep, discipline: FloorDiscipline
) -> list[sheets.PoolSheet]:
    """Each announced pool's sheet, by the pools' numbers; none before the
    announcement. The bouts are the pool's stored ones, so the paper and the
    console agree (spec floor-pools, Pool sheets list the bouts in order)."""
    tid = tournament.id
    draw = pools.draw_of(session, tid, discipline.id)
    if draw is None or draw.announced_at is None:
        return []
    known = people.persons(session, tid, roster(session, tournament))

    def name(key: str) -> str:
        return known[key].name if key in known else key

    pistes = {p.id: p.name for p in read_pistes(session, tid)}
    zone = ZoneInfo(setup_facts(tournament).timezone)
    fmt = _format_of(session, discipline)
    bouts = pools.bouts_of(session, tid, discipline.id)
    # a code nobody could read a photo for is not printed (design
    # read-sheet-photo D10)
    coded = llm_configured()
    found: list[sheets.PoolSheet] = []
    for pool in pools.pools_of(session, draw):
        key = sheetkey.key_for(pool, draw) if coded else None
        start = pool.planned_start
        if start is not None and start.tzinfo is None:
            start = start.replace(tzinfo=UTC)
        found.append(
            sheets.PoolSheet(
                tournament=tournament.display_name,
                discipline=discipline.name,
                number=pool.number,
                piste=pistes.get(pool.piste_id) if pool.piste_id is not None else None,
                start=start.astimezone(zone).strftime("%H:%M") if start is not None else None,
                points=fmt.points_pool if fmt is not None else None,
                fencers=[name(m.entrant_key) for m in pools.members_of(session, pool)],
                bouts=[
                    sheets.SheetBout(b.ordinal, name(b.a_key), name(b.b_key))
                    for b in bouts
                    if b.pool_id == pool.id
                ],
                link=sheetkey.link(key) if key is not None else None,
            )
        )
    return found


def _bracket_heading(session: SessionDep, discipline: FloorDiscipline) -> str:
    """The discipline line of a bracket sheet, with its point targets: the
    elimination's and the final's, a team's per bout with the match total."""
    fmt = _format_of(session, discipline)
    if fmt is None:
        return discipline.name
    parts = [discipline.name]
    if discipline.kind == "team":
        for label, points in (
            ("eliminace", fmt.points_team_bout),
            ("finále", fmt.points_team_final),
        ):
            if points is not None:
                total = team_total(points, discipline.team_min)
                parts.append(f"{label} {points} bodů na střet, celkem do {total}")
    else:
        for label, points in (("eliminace", fmt.points_elim), ("finále", fmt.points_final)):
            if points is not None:
                parts.append(f"{label} do {points} bodů")
    return " · ".join(parts)


@router.get("/{slug}/floor/pools/{discipline_id}/sheets")
def floor_pool_sheets(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> Response:
    """ "Vytisknout skupiny": one PDF of the pools' lists for the
    wall and every pool's sheet, by number."""
    require_console_access(session, tournament, fencer)
    discipline = _discipline(tournament, discipline_id)
    found = _pool_sheets(session, tournament, discipline)
    if not found:
        raise HTTPException(status_code=409, detail="draw_not_announced")
    pdf = sheets.pool_sheets(found, roster=True, face=face_for(tournament))
    return Response(content=pdf, media_type="application/pdf")


@router.get("/{slug}/floor/pools/{discipline_id}/sheets/{number}")
def floor_pool_sheet(
    discipline_id: RowId,
    number: RowId,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> Response:
    """One pool's sheet again, for one that was lost."""
    require_console_access(session, tournament, fencer)
    discipline = _discipline(tournament, discipline_id)
    found = [s for s in _pool_sheets(session, tournament, discipline) if s.number == number]
    if not found:
        raise HTTPException(status_code=404, detail="pool_not_found")
    pdf = sheets.pool_sheets(found, roster=False, face=face_for(tournament))
    return Response(content=pdf, media_type="application/pdf")


@router.get("/{slug}/floor/pools/{discipline_id}/ranking.pdf")
def floor_pools_ranking(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> Response:
    """ "Vytisknout pořadí": the ranking after the pools for the wall, with the
    order of every discipline that takes these pools over."""
    require_console_access(session, tournament, fencer)
    discipline = _discipline(tournament, discipline_id)
    try:
        found = ranking.sections(
            session,
            tournament.id,
            roster(session, tournament),
            discipline,
            setup_facts(tournament).disciplines,
        )
    except pools.Refused as error:
        raise _refused(error) from error
    pdf = sheets.ranking_sheet(tournament.display_name, found, face=face_for(tournament))
    return Response(content=pdf, media_type="application/pdf")


# ------------------------------------------------------------ the bracket
# (spec floor-bracket)


@router.get("/{slug}/floor/bracket/{discipline_id}")
def floor_bracket(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> dict[str, object]:
    """The bracket in its state: the proposal before confirming, then the
    confirmed one, each with all its bouts."""
    require_console_access(session, tournament, fencer)
    found = roster(session, tournament)
    return _bracket_view(session, tournament, found, _discipline(tournament, discipline_id))


def _bracket_view(
    session: SessionDep, tournament: TournamentDep, found: Roster, discipline: FloorDiscipline
) -> dict[str, object]:
    tid = tournament.id
    names = {k: p.name for k, p in people.persons(session, tid, found).items()}
    names.update({t.key: t.name for t in found.teams})
    # a discipline that takes over waits on its source's pools
    source = bracket.source_of(session, discipline.id)
    out: dict[str, object] = {
        "state": bracket.state(session, tid, discipline.id),
        "pools_closed": poolbouts.state(session, tid, source or discipline.id) == "closed",
        "source": source,
        "names": names,
        "proposal": None,
        "bracket": None,
    }
    row = bracket.bracket_of(session, tid, discipline.id)
    if row is None:
        if out["pools_closed"]:
            try:
                out["proposal"] = bracket.propose(session, tid, found, discipline)
            except pools.Refused:
                out["proposal"] = None
        return out
    out["bracket"] = {
        "size": row.size,
        "advancing": row.advancing,
        "third_place": row.third_place,
        "closed_at": row.closed_at,
        "matches": bracket.confirmed_matches(session, row),
    }
    return out


@router.post("/{slug}/floor/bracket/{discipline_id}/confirm", status_code=204)
def floor_bracket_confirm(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """ "Potvrdit postup": freezes the seeded bracket."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        bracket.confirm(
            session,
            tournament.id,
            roster(session, tournament),
            discipline,
            fencer.id,
            datetime.now(UTC),
        )
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.post("/{slug}/floor/bracket/{discipline_id}/reopen", status_code=204)
def floor_bracket_reopen(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    try:
        bracket.reopen(session, tournament.id, discipline.id)
    except pools.Refused as error:
        raise _refused(error) from None
    session.commit()


@router.put("/{slug}/floor/bracket/{discipline_id}/bouts/{bout_id}")
def floor_bracket_record(
    discipline_id: RowId,
    bout_id: RowId,
    data: EliminationResultIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> dict[str, object]:
    """Record or correct an elimination bout; its winner advances. Answers the
    bracket as it now stands."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    now = datetime.now(UTC)
    result = bracket.Result(
        score_a=data.score_a,
        score_b=data.score_b,
        outcome_a=data.outcome_a,
        outcome_b=data.outcome_b,
        note=data.note,
    )
    try:
        moved = bracket.record(
            session,
            tournament.id,
            bout_id,
            result,
            data.version,
            f"user:{fencer.id}",
            now,
            discipline,
        )
    except pools.Refused as error:
        raise _refused(error) from None
    return _after_result(session, tournament, discipline, moved, now)


@router.delete("/{slug}/floor/bracket/{discipline_id}/bouts/{bout_id}/result")
def floor_bracket_delete_result(
    discipline_id: RowId,
    bout_id: RowId,
    version: Annotated[Version, Query()],
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> dict[str, object]:
    """Take an elimination bout's result back; its winner leaves the next
    round. Answers the bracket as it now stands."""
    require_console_access(session, tournament, fencer)
    discipline = _write(tournament, discipline_id)
    now = datetime.now(UTC)
    try:
        moved = bracket.delete_result(session, tournament.id, bout_id, version, now, discipline)
    except pools.Refused as error:
        raise _refused(error) from None
    return _after_result(session, tournament, discipline, moved, now)


def _after_result(
    session: SessionDep,
    tournament: TournamentDep,
    discipline: FloorDiscipline,
    moved: set[str],
    now: datetime,
) -> dict[str, object]:
    # an official beaten here is free for the rest of the elimination, and one
    # let back in is not
    found = roster(session, tournament)
    officiating.after_bout(session, setup_facts(tournament), found, discipline, moved, now)
    session.commit()
    return _bracket_view(session, tournament, found, discipline)


@router.get("/{slug}/floor/bracket/{discipline_id}/sheet")
def floor_bracket_sheet(
    discipline_id: RowId, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> Response:
    """The bracket as PDF, as recorded so far."""
    require_console_access(session, tournament, fencer)
    discipline = _discipline(tournament, discipline_id)
    row = bracket.bracket_of(session, tournament.id, discipline.id)
    if row is None:
        raise HTTPException(status_code=404, detail="bracket_not_found")
    found = roster(session, tournament)
    names = {k: p.name for k, p in people.persons(session, tournament.id, found).items()}
    names.update({t.key: t.name for t in found.teams})
    slots = bracket.slots_of(session, row)
    by_seed: list[str | None] = [None] * row.size
    for (round_, _), slot in slots.items():
        if round_ == 0 and slot.seed is not None and slot.entrant_key is not None:
            by_seed[slot.seed - 1] = names.get(slot.entrant_key, slot.entrant_key)
    advanced: list[list[str | None]] = []
    total = row.size.bit_length() - 1
    for round_ in range(1, total + 1):
        line: list[str | None] = []
        for position in range(row.size // 2**round_):
            slot = slots.get((round_, position))
            fed_by_bye = round_ == 1 and any(
                (s := slots.get((0, 2 * position + i))) is not None and s.bye for i in (0, 1)
            )
            key = slot.entrant_key if slot is not None and not fed_by_bye else None
            line.append(names.get(key, key) if key is not None else None)
        advanced.append(line)
    final = next(
        (b for b in bracket.bouts_of(session, row) if b.round == total - 1 and b.position == 0),
        None,
    )
    champion = bracket._winner(final)  # pyright: ignore[reportPrivateUsage]  # the module's own rule for who won
    advanced[-1] = [names.get(champion, champion) if champion is not None else None]
    try:
        pdf = sheets.bracket_sheet(
            tournament.display_name,
            _bracket_heading(session, discipline),
            row.size,
            by_seed,
            advanced,
            face=face_for(tournament),
        )
    except sheets.NoTemplate:
        raise HTTPException(status_code=409, detail="no_template") from None
    return Response(content=pdf, media_type="application/pdf")


# ------------------------------------------------------------ officials on blocks
# (spec floor-officials)


class SeatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    official_id: RowId | None
    pinned: bool = False


class SeatSwapIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    a: RowId
    b: RowId


def _officials_refused(error: officiating.Refused) -> HTTPException:
    status = 404 if error.code.endswith("_not_found") else 409
    return HTTPException(status_code=status, detail=error.code)


@router.get("/{slug}/floor/officials")
def floor_officials(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> dict[str, object]:
    """Blocks × roles with names, the unfilled seats, club conflicts and pins
    whose block is gone."""
    require_console_access(session, tournament, fencer)
    if not has_floor(tournament):
        raise HTTPException(status_code=404, detail="floor_not_found")
    return officiating.view(session, setup_facts(tournament), roster(session, tournament))


@router.post("/{slug}/floor/officials/run", status_code=204)
def floor_officials_run(tournament: TournamentDep, session: SessionDep, fencer: FencerDep) -> None:
    require_console_access(session, tournament, fencer)
    if not has_floor(tournament):
        raise HTTPException(status_code=404, detail="floor_not_found")
    require_published(tournament)
    officiating.run(
        session, setup_facts(tournament), roster(session, tournament), datetime.now(UTC)
    )
    session.commit()


@router.put("/{slug}/floor/officials/seats/{seat_id}", status_code=204)
def floor_officials_seat(
    seat_id: RowId, data: SeatIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    """Put an official on a seat, pinned or not; a hard rule refuses it."""
    require_console_access(session, tournament, fencer)
    if not has_floor(tournament):
        raise HTTPException(status_code=404, detail="floor_not_found")
    require_published(tournament)
    try:
        officiating.set_seat(
            session,
            setup_facts(tournament),
            roster(session, tournament),
            seat_id,
            data.official_id,
            data.pinned,
        )
    except officiating.Refused as error:
        raise _officials_refused(error) from None
    session.commit()


@router.post("/{slug}/floor/officials/swap", status_code=204)
def floor_officials_swap(
    data: SeatSwapIn, tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> None:
    require_console_access(session, tournament, fencer)
    if not has_floor(tournament):
        raise HTTPException(status_code=404, detail="floor_not_found")
    require_published(tournament)
    try:
        officiating.swap(
            session, setup_facts(tournament), roster(session, tournament), data.a, data.b
        )
    except officiating.Refused as error:
        raise _officials_refused(error) from None
    session.commit()


@router.get("/{slug}/floor/officials/print/{kind}/{subject_id}")
def floor_officials_print(
    kind: Annotated[str, StringConstraints(pattern="^(official|piste)$")],
    subject_id: RowId,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> Response:
    """An official's rozpis, or a piste's sheet, as PDF."""
    require_console_access(session, tournament, fencer)
    if not has_floor(tournament):
        raise HTTPException(status_code=404, detail="floor_not_found")
    pistes = {p.id: p.name for p in read_pistes(session, tournament.id) if p.id is not None}
    title, headers, rows = officiating.print_rows(
        session, setup_facts(tournament), roster(session, tournament), kind, subject_id, pistes
    )
    if not rows:
        raise HTTPException(status_code=404, detail="nothing_to_print")
    pdf = sheets.table_pdf(title, tournament.display_name, headers, rows, face=face_for(tournament))
    return Response(content=pdf, media_type="application/pdf")


# ------------------------------------------------------------ results
# (spec floor-results)


@router.get("/{slug}/floor/results")
def floor_results(
    tournament: TournamentDep, session: SessionDep, fencer: FencerDep
) -> list[dict[str, object]]:
    """Each discipline's final standing, where its bracket is closed."""
    require_console_access(session, tournament, fencer)
    if not has_floor(tournament):
        raise HTTPException(status_code=404, detail="floor_not_found")
    found = roster(session, tournament)
    out: list[dict[str, object]] = []
    for discipline in setup_facts(tournament).disciplines:
        out.append(
            {
                "discipline_id": discipline.id,
                "slug": discipline.slug,
                "name": discipline.name,
                "standing": results.placed(session, tournament.id, found, discipline),
            }
        )
    return out


@router.get("/{slug}/floor/results/{discipline_id}/{fmt}")
def floor_results_export(
    discipline_id: RowId,
    fmt: Annotated[str, StringConstraints(pattern="^(csv|pdf)$")],
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
) -> Response:
    """The standing and every bout as CSV, or the standing as PDF."""
    require_console_access(session, tournament, fencer)
    discipline = _discipline(tournament, discipline_id)
    found = roster(session, tournament)
    if fmt == "csv":
        return Response(
            content=results.csv_export(session, tournament.id, found, discipline),
            media_type="text/csv; charset=utf-8",
        )
    standing = results.placed(session, tournament.id, found, discipline)
    if standing is None:
        raise HTTPException(status_code=409, detail="bracket_open")
    pdf = sheets.table_pdf(
        discipline.name,
        tournament.display_name,
        ["Pořadí", "Jméno", "Klub", "Národnost"],
        [
            [str(r["place"]), str(r["name"]), str(r["club"] or ""), str(r["nationality"] or "")]
            for r in standing
        ],
        face=face_for(tournament),
    )
    return Response(content=pdf, media_type="application/pdf")
