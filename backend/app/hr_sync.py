"""hemaratings.com synchronization: fighters index refresh and rating snapshots.

Drift policy (Decision 8): when a fetch parses to an implausible result the
previous data is kept and the refresh is logged rejected with diagnostics —
no self-healing, no silently degraded index. The HRFetcher protocol is the
network boundary; tests substitute canned HTML.
"""

import html as html_mod
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.hr_index import HRRating, fold
from app.models import (
    HRFighter,
    HRIndexRefresh,
    HRRatingSnapshot,
    HRSnapshotRating,
    Tournament,
)
from app.taxonomy import taxonomy_code

FIGHTERS_URL = "https://hemaratings.com/fighters/"
FIGHTER_DETAILS_URL = "https://hemaratings.com/fighters/details/{hr_id}/"

# A healthy index has ~19k fighters; a parse far below the previous count or
# this floor means the page format drifted, not that HEMA shrank overnight.
MIN_PLAUSIBLE_FIGHTERS = 1000
MIN_FRACTION_OF_PREVIOUS = 0.8

# Each officially rated weapon's HR categories as the fighter page's ratings
# table prints them (verified 2026-10-25, design widen-hr-weapon-coverage D3):
# (Mixed & Men's, Underrepresented Genders & Women's). HSQ Women reads the URG
# category; HSQ has no URG gender of its own. Knife, Messer, Smallsword and
# Sidesword & Dagger are rated only in unofficial categories, which a fighter
# page does not list, so they have none; plastic has none either.
_OFFICIAL_CATEGORIES: dict[str, tuple[str, str]] = {
    "LS": (
        "Mixed & Men's Steel Longsword",
        "Underrepresented Genders & Women's Steel Longsword",
    ),
    "SA": ("Mixed & Men's Steel Sabre", "Underrepresented Genders & Women's Steel Sabre"),
    "RA": (
        "Mixed & Men's Steel Single Rapier",
        "Underrepresented Genders and Women's Steel Single Rapier",
    ),
    "RD": (
        "Mixed & Men's Steel Rapier and Dagger",
        "Underrepresented Genders and Women's Steel Rapier and Dagger",
    ),
    "SB": (
        "Mixed & Men's Steel Sword and Buckler",
        "Underrepresented Genders & Women's Steel Sword and Buckler",
    ),
    "SS": (
        "Mixed & Men's Steel Single Sidesword",
        "Underrepresented Genders & Women's Steel Single Sidesword",
    ),
    "ST": ("Mixed & Men's  Singlestick", "Underrepresented Genders & Women's  Singlestick"),
}

# taxonomy code -> HR category name, matched whole after `_normalize_category`.
# Overridable per tournament via hr_category_map.
DEFAULT_CATEGORY_KEYWORDS: dict[str, str] = {
    taxonomy_code(weapon, gender, ""): women if gender == "W" else mixed_mens
    for weapon, (mixed_mens, women) in _OFFICIAL_CATEGORIES.items()
    for gender in ("", "M", "W")
}


def _normalize_category(name: str) -> str:
    """A category name in the form two spellings of one category share: the
    fighter page's leading list dash dropped, `&` read as `and`, whitespace
    collapsed, case folded (design widen-hr-weapon-coverage D4)."""
    name = name.strip().removeprefix("- ")
    name = re.sub(r"\s*&\s*", " and ", name)
    return " ".join(name.split()).casefold()


class HRFetcher(Protocol):
    def fighters_page(self) -> str: ...

    def fighter_page(self, hr_id: int) -> str | None: ...


class HttpHRFetcher:
    """Real fetcher; paced to be polite to hemaratings.com."""

    def __init__(self, delay_seconds: float = 0.3):
        self._delay = delay_seconds

    def _get(self, url: str) -> str | None:
        import httpx

        time.sleep(self._delay)
        response = httpx.get(
            url,
            headers={"User-Agent": "HEMA-Squire/0.1 (tournament administration)"},
            timeout=60,
            follow_redirects=True,
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.text

    def fighters_page(self) -> str:
        text = self._get(FIGHTERS_URL)
        if text is None:
            # `_get` returns None only on 404. The listing answering one is a
            # source change, not an invariant break — `refresh` catches this
            # and records a failed refresh, which is where it belongs.
            raise RuntimeError("the HR fighters listing answered 404")
        return text

    def fighter_page(self, hr_id: int) -> str | None:
        return self._get(FIGHTER_DETAILS_URL.format(hr_id=hr_id))


def get_hr_fetcher() -> HRFetcher:
    return HttpHRFetcher(delay_seconds=settings.hr_fetch_delay_seconds)


_FIGHTER_ROW = re.compile(r'href="/fighters/details/(\d+)/">([^<]+)</a>', re.DOTALL)
_NATIONALITY = re.compile(r'data-search="([^"]+)"')
_CLUB = re.compile(r'href="/clubs/[^"]+/">([^<]+)</a>')


def parse_fighters_html(html: str) -> list[tuple[int, str, str, str]]:
    """Extract (hr_id, name, nationality, club) rows. Parsed row-by-row so an
    empty club cell never inherits the next fighter's club (v1 lesson)."""
    fighters = []
    for row in re.split(r"(?=<tr[\s>])", html):
        fighter = _FIGHTER_ROW.search(row)
        if not fighter:
            continue
        nationality = _NATIONALITY.search(row)
        club = _CLUB.search(row)
        fighters.append(
            (
                int(fighter.group(1)),
                html_mod.unescape(fighter.group(2)).strip(),
                html_mod.unescape(nationality.group(1)).strip() if nationality else "",
                html_mod.unescape(club.group(1)).strip() if club else "",
            )
        )
    return fighters


def refresh_fighters(session: Session, fetcher: HRFetcher) -> dict:
    """Fetch and replace the fighters index; on an implausible parse keep the
    previous index and log the rejection with diagnostics."""
    previous = session.scalar(select(HRFighter).limit(1))
    previous_count = session.query(HRFighter).count() if previous is not None else 0

    try:
        page = fetcher.fighters_page()
    except Exception as error:
        session.add(HRIndexRefresh(status="failed", detail={"error": str(error)}))
        session.commit()
        return {"status": "failed", "detail": {"error": str(error)}}

    fighters = parse_fighters_html(page)
    seen: set[int] = set()
    unique = []
    for fighter in fighters:
        if fighter[0] not in seen:
            seen.add(fighter[0])
            unique.append(fighter)

    diagnostics: dict[str, int | str] = {
        "fetched_chars": len(page),
        "parsed": len(unique),
        "previous": previous_count,
    }
    floor = max(MIN_PLAUSIBLE_FIGHTERS, int(previous_count * MIN_FRACTION_OF_PREVIOUS))
    if len(unique) < floor:
        diagnostics["reason"] = (
            f"parsed {len(unique)} fighters, plausibility floor is {floor} — "
            "source format drift suspected; previous index kept"
        )
        session.add(
            HRIndexRefresh(status="rejected", fighter_count=len(unique), detail=diagnostics)
        )
        session.commit()
        return {"status": "rejected", "detail": diagnostics}

    session.execute(delete(HRFighter))
    session.add_all(
        HRFighter(
            hr_id=hr_id,
            name=name,
            name_folded=fold(name),
            nationality=nationality or None,
            club=club or None,
        )
        for hr_id, name, nationality, club in unique
    )
    session.add(HRIndexRefresh(status="ok", fighter_count=len(unique), detail=diagnostics))
    session.commit()
    return {"status": "ok", "fighters": len(unique)}


def ensure_index(session: Session, fetcher: HRFetcher) -> dict | None:
    """Populate the index when empty (fresh deployment); no-op otherwise."""
    if session.scalar(select(HRFighter).limit(1)) is not None:
        return None
    return refresh_fighters(session, fetcher)


def index_status(session: Session) -> dict:
    last = session.scalars(
        select(HRIndexRefresh).order_by(HRIndexRefresh.id.desc()).limit(1)
    ).first()
    return {
        "fighters": session.query(HRFighter).count(),
        "last_refresh": None
        if last is None
        else {
            "at": last.fetched_at,
            "status": last.status,
            "fighter_count": last.fighter_count,
            "detail": last.detail,
        },
    }


# --- ratings snapshots ------------------------------------------------------

_RATINGS_TABLE = re.compile(r"<h3>Ratings</h3>.*?<tbody>(.*?)</tbody>", re.DOTALL)
_CELL = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL)


def parse_fighter_ratings(html: str) -> list[tuple[str, float | None, int | None]]:
    """Parse a fighter details page into (category header, rating, rank) rows.
    Columns: Category | Last competed | Rank (current) | Weighted Rating (current) | ...
    """
    table = _RATINGS_TABLE.search(html)
    if not table:
        return []
    rows = []
    for row in re.split(r"<tr[^>]*>", table.group(1)):
        cells = [
            html_mod.unescape(re.sub(r"<[^>]+>", "", cell)).strip() for cell in _CELL.findall(row)
        ]
        if len(cells) < 4 or not cells[0]:
            continue
        rank_match = re.search(r"(\d+)", cells[2])
        try:
            rating = float(cells[3])
        except ValueError:
            rating = None
        rows.append((cells[0], rating, int(rank_match.group(1)) if rank_match else None))
    return rows


def category_keyword(tournament: Tournament, taxonomy_code: str) -> str | None:
    override = tournament.hr_category_map or {}
    return override.get(taxonomy_code, DEFAULT_CATEGORY_KEYWORDS.get(taxonomy_code))


@dataclass(frozen=True)
class FetchedRating:
    hr_id: int
    discipline_code: str
    rating: float | None
    rank: int | None


@dataclass(frozen=True)
class FetchOutcome:
    """What one round of fighter pages gave, before anything is stored.
    `rejected` is set where every page parsed to zero categories — drift."""

    ratings: tuple[FetchedRating, ...]
    missing: tuple[int, ...]
    rejected: dict | None = None


def fetch_ratings(
    tournament: Tournament, fetcher: HRFetcher, hr_ids: list[int], codes: list[str]
) -> FetchOutcome:
    """Fetch the given fighters' current ratings in the given taxonomy codes'
    categories. Writes nothing: the office stores a snapshot of it, the floor
    its own figures (design floor-data-sheet D4)."""
    parsed_pages = 0
    pages_with_ratings = 0
    missing: list[int] = []
    collected: list[FetchedRating] = []
    for hr_id in hr_ids:
        page = fetcher.fighter_page(hr_id)
        if page is None:
            missing.append(hr_id)
            continue
        parsed_pages += 1
        categories = parse_fighter_ratings(page)
        if categories:
            pages_with_ratings += 1
        for code in codes:
            keyword = category_keyword(tournament, code)
            if keyword is None:
                continue
            wanted = _normalize_category(keyword)
            match = next((c for c in categories if _normalize_category(c[0]) == wanted), None)
            if match is not None:
                collected.append(
                    FetchedRating(hr_id=hr_id, discipline_code=code, rating=match[1], rank=match[2])
                )
    if parsed_pages > 0 and pages_with_ratings == 0:
        return FetchOutcome(
            ratings=(),
            missing=tuple(missing),
            rejected={
                "reason": "every fighter page parsed to zero rating categories — "
                "source format drift suspected; no snapshot stored",
                "pages": parsed_pages,
            },
        )
    return FetchOutcome(ratings=tuple(collected), missing=tuple(missing))


def take_snapshot(
    session: Session, tournament: Tournament, fetcher: HRFetcher, hr_ids: list[int]
) -> dict:
    """Fetch current ratings for the given fencers and store a dated snapshot.
    If every page parses to zero categories, the fetch is rejected as drift."""
    # Every discipline the tournament offers, team disciplines among them: a
    # team discipline derives a taxonomy code the way an individual one does,
    # and what its category rates is its fighters (spec team-disciplines, A team
    # discipline carries a rating category for its fighters). A tournament
    # offering only team disciplines mapped no code at all while this filtered,
    # and so fetched a rating for nobody. Distinct taxonomy codes, not one per
    # discipline: tiers of one weapon share a fetch and a rating (design
    # discipline-identity D5)
    # code -> the keyword it is read under; a code with no keyword is not read.
    # Recorded on the snapshot, so a discipline added after it, or a keyword
    # overridden since, reads as not asked (design check-qualification-criteria
    # D2)
    read: dict[str, str] = {}
    for discipline in tournament.disciplines:
        keyword = category_keyword(tournament, discipline.taxonomy_code)
        if keyword is not None:
            read.setdefault(discipline.taxonomy_code, keyword)
    outcome = fetch_ratings(tournament, fetcher, hr_ids, list(read))
    if outcome.rejected is not None:
        return {"status": "rejected", "detail": outcome.rejected}

    snapshot = HRRatingSnapshot(
        tournament_id=tournament.id,
        fencer_count=len(hr_ids),
        hr_ids=list(hr_ids),
        codes=dict(read),
    )
    session.add(snapshot)
    session.add_all(
        HRSnapshotRating(
            snapshot=snapshot,
            hr_id=r.hr_id,
            discipline_code=r.discipline_code,
            rating=r.rating,
            rank=r.rank,
        )
        for r in outcome.ratings
    )
    session.commit()
    return {
        "status": "ok",
        "snapshot_id": snapshot.id,
        "taken_at": _taken_at(snapshot),
        "fencers": len(hr_ids),
        "ratings": len(outcome.ratings),
        "missing": list(outcome.missing),
    }


@dataclass(frozen=True)
class SnapshotCoverage:
    """Whom, and for which categories, the latest snapshot asked, for a tab to
    state whose ratings are not fetched (spec export-tables, A discipline tab
    states whose ratings are not fetched) and for a row to be judged or left
    waiting (spec qualification-check).

    `asked` and `codes` are None on a snapshot taken before each was recorded;
    `rated` holds the identifiers it found any rating for and `rated_codes` the
    taxonomy codes it holds any rating for — the best an old record answers."""

    taken_at: datetime | None
    asked: frozenset[int] | None
    rated: frozenset[int]
    codes: dict[str, str] | None = None
    rated_codes: frozenset[str] = frozenset()

    def read(self, code: str, keyword: str | None) -> bool:
        """Whether the snapshot read `code` under `keyword`, the keyword the
        code maps to now. A keyword overridden since reads as not read."""
        if self.taken_at is None or keyword is None:
            return False
        if self.codes is not None:
            return self.codes.get(code) == keyword
        return code in self.rated_codes

    def _known(self) -> frozenset[int]:
        return self.asked if self.asked is not None else self.rated

    def asked_for(self, hr_id: int, code: str, keyword: str | None) -> bool:
        """Whether the snapshot fetched `hr_id`'s page and read `code` under
        `keyword` (spec hr-integration, A snapshot records the categories it
        asked)."""
        return self.read(code, keyword) and hr_id in self._known()

    def missing(self, hr_ids: set[int], code: str, keyword: str | None) -> int:
        """How many of `hr_ids` no snapshot asked for `code`: with no snapshot,
        or one that did not read the code under its keyword, all of them."""
        if not self.read(code, keyword):
            return len(hr_ids)
        return len(hr_ids - self._known())


def _taken_at(snapshot: HRRatingSnapshot) -> datetime:
    """The snapshot's instant with its zone. SQLite hands it back naive, and
    sent like that the console would read it as local time."""
    taken_at = snapshot.taken_at
    return taken_at if taken_at.tzinfo is not None else taken_at.replace(tzinfo=UTC)


def snapshot_coverage(session: Session, tournament: Tournament) -> SnapshotCoverage:
    snapshot = session.scalars(
        select(HRRatingSnapshot)
        .where(HRRatingSnapshot.tournament_id == tournament.id)
        .order_by(HRRatingSnapshot.id.desc())
        .limit(1)
    ).first()
    if snapshot is None:
        return SnapshotCoverage(taken_at=None, asked=None, rated=frozenset())
    rated = frozenset(
        session.scalars(
            select(HRSnapshotRating.hr_id).where(HRSnapshotRating.snapshot_id == snapshot.id)
        )
    )
    asked = frozenset(snapshot.hr_ids) if snapshot.hr_ids is not None else None
    rated_codes: frozenset[str] = frozenset()
    if snapshot.codes is None:
        rated_codes = frozenset(
            session.scalars(
                select(HRSnapshotRating.discipline_code)
                .where(HRSnapshotRating.snapshot_id == snapshot.id)
                .distinct()
            )
        )
    return SnapshotCoverage(
        taken_at=_taken_at(snapshot),
        asked=asked,
        rated=rated,
        codes=snapshot.codes,
        rated_codes=rated_codes,
    )


def latest_ratings(
    session: Session, tournament: Tournament
) -> tuple[datetime | None, dict[tuple[int, str], HRRating]]:
    """The latest snapshot's ratings as a (hr_id, code) lookup for exports."""
    snapshot = session.scalars(
        select(HRRatingSnapshot)
        .where(HRRatingSnapshot.tournament_id == tournament.id)
        .options(selectinload(HRRatingSnapshot.ratings))
        .order_by(HRRatingSnapshot.id.desc())
        .limit(1)
    ).first()
    if snapshot is None:
        return None, {}
    return _taken_at(snapshot), {
        (r.hr_id, r.discipline_code): HRRating(rating=r.rating, rank=r.rank)
        for r in snapshot.ratings
    }
