"""Fencers the organizer enters by hand at the console.

One endpoint, and the validation that stands between the dialog and the table.
The entry is accepted whole or refused whole: nothing is repaired, guessed at,
or silently dropped (spec etl-console, Strict validation of a manual entry).
"""

import datetime

from fastapi import APIRouter, HTTPException

from app import handentry, manualrows, setup
from app.auth import require_console_access, require_published
from app.models import (
    Discipline,
    DisciplineKind,
    ExtraCategory,
    RegistrationsKeptBy,
    Tournament,
)
from app.routers.registrations import (
    require_something,
    resolve_extras,
    resolve_teams,
    validate_options,
)
from app.routers.tournaments import FencerDep, SessionDep, TournamentDep
from app.schemas import ManualEntryIn, ManualEntryOut, TeamEntryIn

router = APIRouter(prefix="/api/tournaments/{slug}", tags=["manual"])


def _resolve_manual_entry(
    tournament: Tournament, data: ManualEntryIn
) -> list[tuple[Discipline, TeamEntryIn]]:
    """The entry's fit with the tournament's own structure — the sibling of
    `registrations._resolve_selection`, refusing the same way.

    A team discipline is entered as a team, never by naming it on a fencer's
    row, so it is refused among the disciplines as it is there. The checks on
    teams, items, options and an empty entry are the registration's own (design
    add-hand-entered-teams D2). Each mode takes items in one shape: the form's
    where the entry is a registration, a row's names where it is a source row,
    so nothing posted is silently dropped.
    """
    registers = enters_registration(tournament)
    by_slug = {d.slug: d for d in tournament.disciplines}
    unknown = [slug for slug in data.disciplines if slug not in by_slug]
    if unknown:
        raise HTTPException(status_code=422, detail={"unknown_disciplines": unknown})
    wrong_kind = [
        slug for slug in data.disciplines if by_slug[slug].kind != DisciplineKind.INDIVIDUAL
    ]
    if wrong_kind:
        raise HTTPException(status_code=422, detail={"team_discipline_not_individual": wrong_kind})
    if data.teams and not registers:
        # a manual row carries no teams, so a team posted to a manual
        # tournament has nowhere to be kept (spec etl-console, Strict validation
        # of a manual entry)
        raise HTTPException(status_code=422, detail="teams_not_offered")
    if registers and (data.weapon_rentals or data.afterparty):
        # a registration holds items by quantity, as the form names them
        raise HTTPException(status_code=422, detail="items_by_name_not_offered")
    if data.extras and not registers:
        # a source row states its rentals by name and its afterparty as a yes
        raise HTTPException(status_code=422, detail="items_by_quantity_not_offered")
    team_entries = resolve_teams(tournament, data.teams)
    extras = resolve_extras(tournament, data.extras)
    # a row that enters nobody into anything states nothing; the organizer
    # typed it to record a competitor, and items alone do not make one
    require_something([by_slug[slug] for slug in data.disciplines], data.teams, extras, False)
    validate_options(data.extras, {item.id: item for item in tournament.extra_items})

    lent = {item.name for item in tournament.extra_items if item.category == ExtraCategory.RENTAL}
    unknown_rentals = [name for name in data.weapon_rentals if name not in lent]
    if unknown_rentals:
        raise HTTPException(status_code=422, detail={"unknown_rentals": unknown_rentals})
    return team_entries


def enters_registration(tournament: Tournament) -> bool:
    """Whether a hand entry here becomes a registration at once rather than a
    source row: on an automatic tournament, where Squire keeps the list and a
    fencer at the door is placed like any other (design manual-entry-registers
    D1)."""
    return tournament.registrations_kept_by is RegistrationsKeptBy.SQUIRE


@router.post("/manual-rows", response_model=ManualEntryOut, status_code=201)
def create_manual_row(
    data: ManualEntryIn,
    tournament: TournamentDep,
    session: SessionDep,
    fencer: FencerDep,
):
    """A fencer entered by hand. What the entry becomes follows the mode: on an
    automatic tournament a registration at once, placed against capacity and
    sent nothing (`handentry`); on a manual one a source row, issued at the
    next payment intake (design manual-entry-registers D1)."""
    require_console_access(session, tournament, fencer)
    require_published(tournament)
    team_entries = _resolve_manual_entry(tournament, data)
    # the moment the organizer states, or now read in the tournament's own zone
    # — the frame every moment in the table is read in (design D5)
    zone = setup.zone_for(tournament)
    registered_at = data.registered_at or datetime.datetime.now(zone)
    disciplines = list(dict.fromkeys(data.disciplines))
    rentals = list(dict.fromkeys(data.weapon_rentals))
    if data.condition and not enters_registration(tournament):
        # a manual tournament queues nobody, so a condition would have nothing
        # to govern (spec etl-console, Manual entry fields follow the
        # tournament's structure)
        raise HTTPException(status_code=422, detail="condition_not_offered")
    if enters_registration(tournament):
        by_slug = {d.slug: d for d in tournament.disciplines}
        registration = handentry.register(
            session,
            tournament,
            name=data.name,
            nationality=data.nationality,
            club=data.club,
            hr_id=data.hr_id,
            email=data.email,
            # a registration holds an instant; a stated moment with no zone is
            # the tournament's own wall clock, as the dialog presents it
            registered_at=(
                registered_at
                if registered_at.tzinfo is not None
                else registered_at.replace(tzinfo=zone)
            ).astimezone(datetime.UTC),
            disciplines=[by_slug[slug] for slug in disciplines],
            teams=team_entries,
            extras=data.extras,
            notes=data.notes,
            condition=set(data.condition),
        )
        return ManualEntryOut(
            registration_id=registration.id, team_ids=[team.id for team in registration.teams]
        )
    row = manualrows.create(
        session,
        tournament,
        fencer.id,
        name=data.name,
        nationality=data.nationality,
        club=data.club,
        hr_id=data.hr_id,
        email=data.email,
        registered_at=registered_at,
        # deduplicated, keeping the organizer's order: one enters a discipline
        # once and borrows one of an item, as a parsed row does
        disciplines=disciplines,
        weapon_rentals=rentals,
        afterparty=data.afterparty,
        notes=data.notes,
    )
    return ManualEntryOut(row_id=row.id)
