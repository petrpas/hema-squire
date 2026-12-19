"""Board's reads and writes: current sources, Board's rules and their journal,
publication (design add-board D1, D2, D6, D8)."""

from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import rules as office_rules
from app.board import standing
from app.models import (
    BoardPublication,
    BoardSource,
    Discipline,
    DisciplineKind,
    Fencer,
    Rule,
    Tournament,
)

STANDING = "standing"


def discipline_by_slug(tournament: Tournament, slug: str) -> Discipline:
    for discipline in tournament.disciplines:
        if discipline.slug == slug:
            return discipline
    raise HTTPException(status_code=404, detail="discipline_not_found")


def current_sources(session: Session, tournament: Tournament) -> dict[int, BoardSource]:
    """Each discipline's current standing source, by discipline id."""
    found = session.scalars(
        select(BoardSource)
        .where(
            BoardSource.tournament_id == tournament.id,
            BoardSource.layer == STANDING,
            BoardSource.superseded_at.is_(None),
        )
        .options(selectinload(BoardSource.loader))
    ).all()
    return {source.discipline_id: source for source in found}


def all_sources(session: Session, tournament: Tournament) -> list[BoardSource]:
    return list(
        session.scalars(
            select(BoardSource)
            .where(BoardSource.tournament_id == tournament.id)
            .options(selectinload(BoardSource.loader))
            .order_by(BoardSource.id)
        )
    )


def board_rules(session: Session, tournament: Tournament) -> list[Rule]:
    """Board's live rules in creation order: the ones Office's replay leaves out."""
    return list(
        session.scalars(
            select(Rule)
            .where(
                Rule.tournament_id == tournament.id,
                Rule.phase == office_rules.BOARD_PHASE,
                Rule.deleted_at.is_(None),
            )
            .order_by(Rule.id)
        )
    )


def _view(rule: Rule) -> standing.RuleView:
    return standing.RuleView(id=rule.id, kind=rule.kind, target=rule.target, payload=rule.payload)


def load(session: Session, tournament: Tournament) -> standing.Board:
    """The board as the organizer and the public read it now."""
    current = current_sources(session, tournament)
    sources: dict[str, list[dict[str, Any]] | None] = {}
    teams: dict[str, bool] = {}
    for discipline in tournament.disciplines:
        source = current.get(discipline.id)
        sources[discipline.slug] = list(source.rows) if source is not None else None
        teams[discipline.slug] = discipline.kind is DisciplineKind.TEAM
    return standing.replay(
        sources, teams, [_view(rule) for rule in board_rules(session, tournament)]
    )


def create_rule(
    session: Session,
    tournament: Tournament,
    actor: Fencer,
    kind: str,
    target: str,
    payload: dict[str, Any],
) -> Rule:
    rule = Rule(
        tournament_id=tournament.id,
        phase=office_rules.BOARD_PHASE,
        kind=kind,
        target=target,
        payload=payload,
        created_by=actor.id,
    )
    session.add(rule)
    session.flush()
    office_rules.journal(session, rule, "created", actor)
    return rule


def delete_rule(session: Session, rule: Rule, actor: Fencer, at: datetime | None = None) -> None:
    rule.deleted_at = at or datetime.now(UTC)
    rule.deleted_by = actor.id
    office_rules.journal(session, rule, "deleted", actor)


def get_rule(session: Session, tournament: Tournament, rule_id: int) -> Rule:
    rule = session.get(Rule, rule_id)
    if (
        rule is None
        or rule.tournament_id != tournament.id
        or rule.phase != office_rules.BOARD_PHASE
        or rule.deleted_at is not None
    ):
        raise HTTPException(status_code=404, detail="rule_not_found")
    return rule


def order_rules(session: Session, tournament: Tournament, slug: str) -> list[Rule]:
    prefix = standing.order_target(slug, "")
    return [
        rule
        for rule in board_rules(session, tournament)
        if rule.kind == standing.ORDER and rule.target.startswith(prefix)
    ]


def drop_order(session: Session, tournament: Tournament, slug: str, actor: Fencer) -> int:
    """Delete every ordering rule of one discipline, each journaled (design
    add-board D6). The caller commits."""
    doomed = order_rules(session, tournament, slug)
    at = datetime.now(UTC)
    for rule in doomed:
        delete_rule(session, rule, actor, at)
    return len(doomed)


def live_publication(
    session: Session, tournament: Tournament, discipline_id: int | None = None
) -> list[BoardPublication]:
    query = select(BoardPublication).where(
        BoardPublication.tournament_id == tournament.id,
        BoardPublication.withdrawn_at.is_(None),
    )
    if discipline_id is not None:
        query = query.where(BoardPublication.discipline_id == discipline_id)
    return list(session.scalars(query))


def published_ids(session: Session, tournament: Tournament) -> set[int]:
    return {publication.discipline_id for publication in live_publication(session, tournament)}
