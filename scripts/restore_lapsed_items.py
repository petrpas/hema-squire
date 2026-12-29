"""One-shot repair: item registrations that were given a payment window although
their event is set to reservation without deposit.

    cd backend && uv run python ../scripts/restore_lapsed_items.py SLUG
    cd backend && uv run python ../scripts/restore_lapsed_items.py SLUG --apply

Run it after deploying the change hold-items-until-deadline; before that the
running application would keep opening the same windows. In production the
scripts are not in the image, so it goes in through standard input:

    docker compose -f deploy/docker-compose.yml exec -T app \\
        python - SLUG < scripts/restore_lapsed_items.py

Without --apply it only prints what it would do. With it, an unpaid reserved
registration loses its window and owes by the seating deadline, and an expired
one is reserved again, in registration order, as long as what it holds still has
a free place. One whose place is gone is named and left expired. Reminders are
re-armed, because one already sent named the wrong date.

It sends no mail: whoever was told their reservation expired has to be told
otherwise by the organizer.
"""

import sys
from pathlib import Path
from typing import TYPE_CHECKING

sys.path.insert(0, str(Path.cwd()))  # run from backend/ (or /app in the image)

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

    from app.models import Tournament


def repair(session: Session, tournament: Tournament) -> list[str]:
    """Make the repair in the session, uncommitted, and say what it did."""
    from datetime import UTC, datetime

    from sqlalchemy import select

    from app import matching, setup
    from app.models import PaymentEvent, PaymentMode, Registration, RegistrationState

    if setup.seating_deadline_passed(tournament, datetime.now(UTC)):
        return ["the seating deadline has passed; nothing is changed"]
    lines: list[str] = []
    for registration in session.scalars(
        select(Registration)
        .where(
            Registration.tournament_id == tournament.id,
            Registration.state.in_((RegistrationState.RESERVED, RegistrationState.EXPIRED)),
            Registration.expires_at.is_not(None),
        )
        .order_by(Registration.registered_at, Registration.id)
    ).all():
        if (
            not registration.items_only
            or registration.settled
            or setup.owing_mode(tournament, registration) is not PaymentMode.RESERVATION
            or not setup.clocks_run(tournament, registration)
        ):
            continue
        label = f"VS {registration.vs}"
        lapsed = registration.state is RegistrationState.EXPIRED
        if lapsed and not matching.seats_free(session, registration):
            lines.append(f"{label}: left expired, its place is taken")
            continue
        registration.state = RegistrationState.RESERVED
        registration.expires_at = None
        registration.reminded_at = None
        if lapsed:
            session.add(
                PaymentEvent(
                    tournament_id=tournament.id,
                    registration_id=registration.id,
                    kind="reinstated_by_repair",
                    detail=f"{registration.audit_label}: expired before the seating deadline",
                )
            )
        # the next one's free place is counted with this one back in
        session.flush()
        lines.append(f"{label}: " + ("reserved again" if lapsed else "window removed"))
    return lines


def main() -> None:
    from sqlalchemy import select
    from sqlalchemy.orm import Session

    from app.db import engine
    from app.models import Tournament

    arguments = [argument for argument in sys.argv[1:] if argument != "--apply"]
    if len(arguments) != 1:
        sys.exit(__doc__)
    apply = "--apply" in sys.argv[1:]
    with Session(engine) as session:
        tournament = session.scalar(select(Tournament).where(Tournament.slug == arguments[0]))
        if tournament is None:
            sys.exit(f"no tournament {arguments[0]}")
        lines = repair(session, tournament)
        print("\n".join(lines) or "nothing to repair")
        if apply:
            session.commit()
            print("applied")
        else:
            session.rollback()
            print("dry run, nothing written; add --apply to write it")


if __name__ == "__main__":
    main()
