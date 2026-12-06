"""A discipline's qualification criteria: which are valid, which are in force,
and whether a row meets them.

What this module decides is whether a list of conditions may be stored on a
discipline (`validate`, design add-qualification-criteria D3), which stored
conditions a reader is shown (`in_force`, design D4), and how one row of the
console reads against them (`qualify`, design check-qualification-criteria
D1). Each is decided here once, so the discipline routes, the restore, the
export tables and every answer carrying a discipline cannot disagree. A
judgement moves nobody: it is the console's to show (spec qualification-check).
"""

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from app import constraints, hr_sync
from app.errors import FieldValidationError
from app.models import (
    CriterionBound,
    CriterionKind,
    Discipline,
    DisciplineCriterion,
    DisciplineKind,
    Tournament,
)
from app.schemas import CriterionIn

RATINGS_KINDS = frozenset({CriterionKind.HR_RATING, CriterionKind.HR_RANK})

THRESHOLD_MAX = {
    CriterionKind.HR_RATING: constraints.QUALIFICATION_RATING_MAX,
    CriterionKind.HR_RANK: constraints.QUALIFICATION_RANK_MAX,
}


@dataclass(frozen=True)
class Condition:
    """One condition as `validate` reads it, whichever of a request, a stored
    row or a restored document it came from."""

    kind: CriterionKind
    bound: CriterionBound | None
    threshold: int | None
    text: str | None


def conditions(items: Iterable[CriterionIn | DisciplineCriterion]) -> list[Condition]:
    return [Condition(item.kind, item.bound, item.threshold, item.text) for item in items]


def accepts_ratings(tournament: Tournament, kind: DisciplineKind, taxonomy_code: str) -> bool:
    """Whether a discipline may carry HEMA Ratings conditions: an individual
    one whose taxonomy code maps to a rating category. A team's figures are its
    members', and a weapon outside the taxonomy has no category to read."""
    return kind == DisciplineKind.INDIVIDUAL and bool(
        hr_sync.category_keyword(tournament, taxonomy_code)
    )


def _error(index: int | None, code: str, params: dict | None = None, *, field: str = "") -> dict:
    path = "qualification" if index is None else f"qualification.{index}"
    if field:
        path = f"{path}.{field}"
    return {"field": path, "code": code, "params": params or {}}


def _shape_errors(index: int, condition: Condition) -> list[dict]:
    """The columns a condition's kind requires, within their bounds. The schema
    states the same bounds statically; a restored document never passed it."""
    if condition.kind == CriterionKind.TEXT:
        text = (condition.text or "").strip()
        if condition.bound is not None or condition.threshold is not None:
            return [_error(index, "qualification_malformed")]
        if not text:
            return [_error(index, "required", field="text")]
        if len(text) > constraints.QUALIFICATION_TEXT_MAX_LENGTH:
            return [
                _error(
                    index,
                    "too_long",
                    {"max": constraints.QUALIFICATION_TEXT_MAX_LENGTH},
                    field="text",
                )
            ]
        return []
    if condition.text is not None:
        return [_error(index, "qualification_malformed")]
    errors: list[dict] = []
    if condition.bound is None:
        errors.append(_error(index, "required", field="bound"))
    ceiling = THRESHOLD_MAX[condition.kind]
    if condition.threshold is None:
        errors.append(_error(index, "required", field="threshold"))
    elif not constraints.QUALIFICATION_THRESHOLD_MIN <= condition.threshold <= ceiling:
        errors.append(
            _error(
                index,
                "out_of_range",
                {"min": constraints.QUALIFICATION_THRESHOLD_MIN, "max": ceiling},
                field="threshold",
            )
        )
    return errors


def _range_is_empty(kind: CriterionKind, reaches: int, short_of: int) -> bool:
    """Whether `reaches` and `short_of` of one metric leave nobody between
    them. Higher is better for a rating, so at least A and below B needs A < B;
    lower is better for a rank, so in the top A and outside the top B needs
    B < A (design D2)."""
    if kind == CriterionKind.HR_RATING:
        return reaches >= short_of
    return short_of >= reaches


def problems(
    tournament: Tournament,
    kind: DisciplineKind,
    taxonomy_code: str,
    criteria: Sequence[Condition],
) -> list[dict]:
    """Every rule the conditions break, as field errors naming the condition by
    its index. Empty when they may be stored."""
    if len(criteria) > constraints.QUALIFICATION_MAX_CONDITIONS:
        return [
            _error(
                None, "qualification_too_many", {"max": constraints.QUALIFICATION_MAX_CONDITIONS}
            )
        ]
    errors: list[dict] = []
    ratings_accepted = accepts_ratings(tournament, kind, taxonomy_code)
    # (metric, bound) -> index of the condition that holds it
    held: dict[tuple[CriterionKind, CriterionBound], int] = {}
    for index, condition in enumerate(criteria):
        shape = _shape_errors(index, condition)
        if shape:
            errors.extend(shape)
            continue
        if condition.kind not in RATINGS_KINDS:
            continue
        if not ratings_accepted:
            errors.append(_error(index, "qualification_needs_rating_category"))
            continue
        bound = condition.bound
        if bound is None:
            continue
        key = (condition.kind, bound)
        if key in held:
            errors.append(_error(index, "qualification_repeated_bound"))
            continue
        held[key] = index
    for metric in RATINGS_KINDS:
        reaches_at = held.get((metric, CriterionBound.REACHES))
        short_of_at = held.get((metric, CriterionBound.SHORT_OF))
        if reaches_at is None or short_of_at is None:
            continue
        reaches = criteria[reaches_at].threshold
        short_of = criteria[short_of_at].threshold
        if reaches is None or short_of is None:
            continue
        if _range_is_empty(metric, reaches, short_of):
            errors.extend(
                _error(index, "qualification_empty_range")
                for index in sorted((reaches_at, short_of_at))
            )
    return errors


def validate(
    tournament: Tournament,
    kind: DisciplineKind,
    taxonomy_code: str,
    criteria: Sequence[Condition],
) -> None:
    """Refuse conditions a discipline of this kind and classification may not
    carry, naming each offending condition (spec qualification-criteria). Run on
    the discipline as it will be after the save, so a change of kind or weapon
    under a stored rating condition is refused like the condition itself."""
    errors = problems(tournament, kind, taxonomy_code, criteria)
    if errors:
        raise FieldValidationError(errors)


def rows(criteria: Sequence[Condition]) -> list[DisciplineCriterion]:
    """The rows a validated list is stored as, in its order. Free text is kept
    trimmed, as the schema delivers it."""
    return [
        DisciplineCriterion(
            ordinal=ordinal,
            kind=condition.kind,
            bound=condition.bound,
            threshold=condition.threshold,
            text=condition.text.strip() if condition.text is not None else None,
        )
        for ordinal, condition in enumerate(criteria)
    ]


@dataclass(frozen=True)
class Meets:
    """The row meets every HEMA Ratings condition of its discipline."""


@dataclass(frozen=True)
class Fails:
    """The row fails the conditions `failed` lists, by their positions in the
    conditions judged — the list in force, in the order the console holds it
    as the discipline's `qualification`, which carries no ids."""

    failed: tuple[int, ...]


@dataclass(frozen=True)
class Waiting:
    """The row's fencer is bound to a profile that no snapshot has asked for
    the discipline's category: their figures exist and have not been read."""


Judgement = Meets | Fails | Waiting


def _met(criterion: DisciplineCriterion, rating: float, rank: float) -> bool:
    """Whether one HEMA Ratings condition holds, with the half-open bounds of
    add-qualification-criteria D2: higher is better for a rating, lower for a
    rank."""
    threshold = criterion.threshold
    if threshold is None:
        return True
    reaches = criterion.bound == CriterionBound.REACHES
    if criterion.kind == CriterionKind.HR_RATING:
        return rating >= threshold if reaches else rating < threshold
    return rank <= threshold if reaches else rank > threshold


def qualify(
    row: Mapping[str, Any],
    slug: str,
    conditions: Sequence[DisciplineCriterion],
    asked: bool,
) -> Judgement:
    """Judge one row of discipline `slug` against its conditions, as of now
    (spec qualification-check, A row is judged against its discipline's
    conditions as of now; design check-qualification-criteria D1).

    The figures are the row's as replayed, so a rating the organizer typed is
    the one judged and the rank is always the register's. A missing rating
    reads as 0 and a missing rank as infinite: no profile, no rating in the
    category and a vanished page are all an amateur, and a fencer HEMA Ratings
    holds a rating but no rank for — inactive for 24 months — is unranked with
    the rating kept. A bound fencer the latest snapshot did not ask for this
    category (`asked` false) is waiting, never an amateur: reading them as one
    would pass a strong fencer into a lower tier."""
    if not any(c.kind in RATINGS_KINDS for c in conditions):
        return Meets()
    if row.get("hr_id") is not None and not asked:
        return Waiting()
    rating_value = (row.get("ratings") or {}).get(slug)
    rank_value = (row.get("ranks") or {}).get(slug)
    rating = float(rating_value) if rating_value is not None else 0.0
    rank = float(rank_value) if rank_value is not None else math.inf
    failed = tuple(
        position
        for position, c in enumerate(conditions)
        if c.kind in RATINGS_KINDS and not _met(c, rating, rank)
    )
    return Fails(failed) if failed else Meets()


def in_force(tournament: Tournament, discipline: Discipline) -> list[DisciplineCriterion]:
    """The conditions a reader is shown: none while the tournament's
    qualification feature is off, otherwise the stored ones less any HEMA
    Ratings condition the discipline can no longer be measured by — which only a
    category map changed through the API leaves behind (design D4). Kept, not
    deleted: mapping the code again brings it back."""
    if not tournament.feature_qualification:
        return []
    ratings_accepted = accepts_ratings(tournament, discipline.kind, discipline.taxonomy_code)
    return [
        criterion
        for criterion in discipline.criteria
        if ratings_accepted or criterion.kind not in RATINGS_KINDS
    ]
