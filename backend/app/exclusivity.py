"""Which individual disciplines a fencer may not enter together (spec
discipline-exclusivity, design add-discipline-exclusivity).

A tournament holds a set of exclusive pairs, stored as `DisciplineExclusion`
rows. Everything about them lives here:

- the seed a discipline gets when it is created (`opposed`, `seed`), and the
  same seed over a whole tournament for a document older than the pairs
  (`seed_all`)
- the pairs as the payloads and the export state them (`pairs`), and the
  whole-set write Setup sends (`replace`)
- how many live registrations hold each pair (`pairs_held`)
- the one check, on the fencer's own submissions (`refuse_new_pairs`)

The organizer is never bound: nothing on an organizer's path calls the check.
"""

from collections.abc import Iterable, Sequence
from itertools import combinations

from fastapi import HTTPException
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.models import (
    Discipline,
    DisciplineExclusion,
    DisciplineKind,
    Registration,
    RegistrationDiscipline,
    RegistrationState,
)

# the refusal of a fencer's submission; its detail lists the offending pairs
EXCLUSIVE_DISCIPLINES = "exclusive_disciplines"

# a live registration: neither cancelled nor expired (spec discipline-exclusivity)
_ENDED = (RegistrationState.CANCELLED, RegistrationState.EXPIRED)


def opposed(a: Discipline, b: Discipline) -> bool:
    """The seed rule: men's and women's divisions of one weapon and one
    material (spec discipline-exclusivity, Men's and women's divisions of one
    weapon are seeded as exclusive). An open discipline has no opposite, and
    tiers of one classification combine. Mirrored in the frontend's
    `exclusivity.ts`, and tested over the same table on both sides."""
    return (
        a.kind == DisciplineKind.INDIVIDUAL
        and b.kind == DisciplineKind.INDIVIDUAL
        and a.weapon == b.weapon
        and a.material == b.material
        and {a.gender, b.gender} == {"M", "W"}
    )


# kinds are compared by value throughout: a restore builds its disciplines from
# the document's strings, and they are read back here before any refresh


def _row(a: Discipline, b: Discipline) -> DisciplineExclusion:
    low, high = sorted((a.id, b.id))
    return DisciplineExclusion(discipline_a_id=low, discipline_b_id=high)


def _tournament_disciplines(session: Session, tournament_id: int) -> list[Discipline]:
    """Read from the database rather than `Tournament.disciplines`, which a
    restore never populates: its disciplines are added by `tournament_id`."""
    return list(
        session.scalars(
            select(Discipline)
            .where(Discipline.tournament_id == tournament_id)
            .order_by(Discipline.ordinal, Discipline.id)
        )
    )


def seed(session: Session, discipline: Discipline) -> None:
    """Write the pairs a newly created discipline is seeded with. Called once,
    at creation, after the flush that gave it an id; a later edit of its
    classification never calls it (owner, option a)."""
    for other in _tournament_disciplines(session, discipline.tournament_id):
        if other.id != discipline.id and opposed(discipline, other):
            session.add(_row(discipline, other))


def seed_all(session: Session, tournament_id: int) -> None:
    """The seed over every pair of a tournament's disciplines: what the
    migration wrote for every tournament existing when the pairs were
    introduced, and so what a document older than them restores with."""
    for a, b in combinations(_tournament_disciplines(session, tournament_id), 2):
        if opposed(a, b):
            session.add(_row(a, b))


def _stored(session: Session, discipline_ids: Iterable[int]) -> list[DisciplineExclusion]:
    ids = list(discipline_ids)
    if not ids:
        return []
    return list(
        session.scalars(
            select(DisciplineExclusion).where(DisciplineExclusion.discipline_a_id.in_(ids))
        )
    )


def pairs(session: Session, disciplines: Sequence[Discipline]) -> list[tuple[str, str]]:
    """The exclusive pairs among these disciplines as slug pairs, each pair and
    the list in the order the disciplines are given — the tournament's order,
    as every payload states them."""
    place = {d.id: i for i, d in enumerate(disciplines)}
    found = sorted(
        sorted((place[row.discipline_a_id], place[row.discipline_b_id]))
        for row in _stored(session, place)
        if row.discipline_a_id in place and row.discipline_b_id in place
    )
    return [(disciplines[i].slug, disciplines[j].slug) for i, j in found]


def replace(
    session: Session, disciplines: Sequence[Discipline], slug_pairs: Iterable[Sequence[str]]
) -> None:
    """Replace the tournament's pairs with exactly these (design D4). Every
    pair is checked before anything is deleted, so a refused save stores
    nothing. A pair repeated, in either order, is one pair."""
    by_slug = {d.slug: d for d in disciplines}
    wanted: dict[tuple[int, int], tuple[Discipline, Discipline]] = {}
    for pair in slug_pairs:
        if len(pair) != 2:
            raise HTTPException(status_code=422, detail="exclusion_malformed")
        first, second = (by_slug.get(slug) for slug in pair)
        if first is None or second is None:
            raise HTTPException(status_code=422, detail="exclusion_unknown_discipline")
        if first.kind != DisciplineKind.INDIVIDUAL or second.kind != DisciplineKind.INDIVIDUAL:
            raise HTTPException(status_code=422, detail="exclusion_team_discipline")
        if first.id == second.id:
            raise HTTPException(status_code=422, detail="exclusion_same_discipline")
        low, high = sorted((first.id, second.id))
        wanted[(low, high)] = (first, second)
    clear(session, [d.id for d in disciplines])
    session.flush()
    for first, second in wanted.values():
        session.add(_row(first, second))


def clear(session: Session, discipline_ids: Iterable[int]) -> None:
    """Delete every pair any of these disciplines holds: a discipline deleted,
    one turned into a team discipline, a tournament deleted, or the whole set
    about to be replaced. Explicit, as for the qualification criteria; the
    foreign keys' cascade is the backstop."""
    ids = list(discipline_ids)
    if not ids:
        return
    session.execute(
        delete(DisciplineExclusion).where(
            or_(
                DisciplineExclusion.discipline_a_id.in_(ids),
                DisciplineExclusion.discipline_b_id.in_(ids),
            )
        )
    )


def pairs_held(session: Session, disciplines: Sequence[Discipline]) -> list[tuple[str, str, int]]:
    """For every pair of these individual disciplines that live registrations
    hold both of, exclusive or not, how many do: one grouped self-join (design
    D3). The dialog needs counts for pairs the organizer is about to make
    exclusive, not only for stored ones. Seated or queued alike."""
    place = {d.id: i for i, d in enumerate(disciplines) if d.kind == DisciplineKind.INDIVIDUAL}
    if len(place) < 2:
        return []
    first = aliased(RegistrationDiscipline)
    second = aliased(RegistrationDiscipline)
    rows = session.execute(
        select(first.discipline_id, second.discipline_id, func.count())
        .join(second, second.registration_id == first.registration_id)
        .join(Registration, Registration.id == first.registration_id)
        .where(
            first.discipline_id < second.discipline_id,
            first.discipline_id.in_(place),
            second.discipline_id.in_(place),
            Registration.state.not_in(_ENDED),
        )
        .group_by(first.discipline_id, second.discipline_id)
    ).all()
    held = sorted((*sorted((place[a], place[b])), count) for a, b, count in rows)
    return [(disciplines[i].slug, disciplines[j].slug, count) for i, j, count in held]


def refuse_new_pairs(session: Session, selected: Sequence[Discipline], held: set[int]) -> None:
    """Refuse a fencer's submission whose selection includes an exclusive pair
    the registration does not already hold (spec discipline-exclusivity, A
    fencer's submission may not create an exclusive pair). `held` is the ids of
    the individual disciplines the registration holds before the submission,
    empty for a new one; a pair is held when both its disciplines are.

    Called before anything of the submission is written, on the fencer's two
    paths only — never inside `_resolve_selection`, which the previews share."""
    ordered = [d for d in selected if d.kind == DisciplineKind.INDIVIDUAL]
    place = {d.id: i for i, d in enumerate(ordered)}
    offending = sorted(
        sorted((place[row.discipline_a_id], place[row.discipline_b_id]))
        for row in _stored(session, place)
        if row.discipline_b_id in place
        and not (row.discipline_a_id in held and row.discipline_b_id in held)
    )
    if offending:
        raise HTTPException(
            status_code=422,
            detail={
                EXCLUSIVE_DISCIPLINES: [[ordered[i].slug, ordered[j].slug] for i, j in offending]
            },
        )
