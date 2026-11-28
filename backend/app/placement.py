"""Where a registration's placements stand: seated, or queued.

Called by every road that places a registration — the fencer's own submission,
their amendment, and an organizer's hand entry — so the rule is stated once
(design participation-condition D2). A new registration's teams are entered here
too, by the submission and the hand entry alike (design add-hand-entered-teams
D1).

Without a participation condition each discipline is placed against its own
capacity. With one, the condition is met or it is not: met, its disciplines are
seated together and the rest placed on their own; not met, every placement waits,
because a fencer who attends only if they get every discipline of the condition
holds no seat anywhere while any of them is full (spec registration,
Participation condition).
"""

import datetime
from collections.abc import Iterable, Sequence
from typing import Protocol

from app.models import Discipline, Registration, RegistrationDiscipline, Team


class NamedTeam(Protocol):
    """What a team entry carries into its creation: the name it is entered
    under, and nothing else — its roster is filled afterwards."""

    name: str


def condition_unmet(entries: Iterable[RegistrationDiscipline], full: set[str]) -> bool:
    """Whether a discipline of the registration's condition has no free place."""
    return any(entry.conditional and entry.discipline.slug in full for entry in entries)


def place(entries: list[RegistrationDiscipline], full: set[str]) -> None:
    """Set `is_substitute` on a registration's individual entries.

    `full` names the disciplines with no free place for this registration —
    every discipline once seating has settled (`availability.queued_on_entry`).
    A condition that cannot be met queues every entry, inside it and outside it;
    otherwise each entry is queued exactly when its own discipline is full, which
    for a met condition seats its disciplines together."""
    if condition_unmet(entries, full):
        for entry in entries:
            entry.is_substitute = True
        return
    for entry in entries:
        entry.is_substitute = entry.discipline.slug in full


def enter_teams(
    registration: Registration,
    team_entries: Sequence[tuple[Discipline, NamedTeam]],
    waitlisted: Sequence[bool],
    at: datetime.datetime,
) -> None:
    """Append a new registration's teams, each seated or waitlisted as
    `availability.teams_waitlisted_on_entry` decided, with an empty roster.

    Entered at `at`: a team's entry and its waitlist moment are one instant,
    which is how a later demotion is told apart (spec team-disciplines, Team
    capacity and the team waitlist). An amendment keeps its existing teams by
    id and is not a caller."""
    for (discipline, team_in), is_waitlisted in zip(team_entries, waitlisted, strict=True):
        registration.teams.append(
            Team(
                tournament_id=discipline.tournament_id,
                discipline=discipline,
                name=team_in.name,
                waitlisted=is_waitlisted,
                created_at=at,
                waitlisted_since=at,
            )
        )
