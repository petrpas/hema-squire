"""Fighters-index access for HR binding, matching, and search.

The index is DB-backed (task 1.4): populated by hr_sync.refresh_fighters,
auto-populated in the background when empty at startup, manually refreshable.
StubHRIndex remains the fixture implementation tests override with. The
FastAPI dependency `get_hr_index` is the single swap point.
"""

import unicodedata
from collections.abc import Callable, Iterable
from difflib import SequenceMatcher
from typing import Annotated, NamedTuple, Protocol

import pycountry
from fastapi import Depends
from pydantic import BaseModel, computed_field
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db import get_session
from app.models import HRFighter


class HRProfile(BaseModel):
    hr_id: int
    name: str
    nationality: str | None
    club: str | None
    # true when some account already binds this hr_id (design D1); filled in
    # by the /api/hr/search endpoint, not by HRIndex itself.
    claimed: bool = False

    @computed_field
    @property
    def country(self) -> str | None:
        """The country the index's spelling names, as its alpha-2 code: what the
        account form's nationality picker is filled with on confirmation
        (design add-signup-nationality-club D1)."""
        return country_code(self.nationality)


class HRRating(BaseModel):
    rating: float | None
    rank: int | None


class RatingMaps(NamedTuple):
    """What the latest ratings snapshot holds for one HR ID, per discipline
    slug: the rating, the rank, and the slugs whose fetched page states a rating
    and no rank — HEMA Ratings withholds the rank of a fencer inactive for 24
    months (design check-qualification-criteria D3)."""

    ratings: dict[str, float | None]
    ranks: dict[str, int | None]
    inactive: list[str]


# `sheet` builds it; `rules.replay` reseeds a rebound row by it.
RatingLookup = Callable[[int | None], RatingMaps]


class HRIndex(Protocol):
    def search(self, query: str, nationality: str | None = None) -> list[HRProfile]: ...

    def get(self, hr_id: int) -> HRProfile | None: ...

    def by_name_key(self, name: str) -> list[HRProfile]: ...

    def nationalities(self) -> list[str]: ...

    def clubs(self, country: str) -> list[str]: ...


def fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def name_key(text: str) -> tuple[str, ...]:
    """A name reduced to its folded words, order disregarded: "Jan Novák" and
    "Novák Jan" are one person under two conventions and share a key.

    Not a subset test — a word one name carries and the other does not makes
    two keys, so "Jan Petr Novák" and "Jan Novák" do not agree (spec
    table-import, LLM matching to HEMA Ratings).
    """
    return tuple(sorted(word for word in fold(text or "").split() if word))


# The registration and the index name a country in different vocabularies: a
# registration writes an ISO code ("CZ", "DE"), the index writes an English name
# ("Czech Republic", "Germany"). Nothing compares them as strings — "DE" is not a
# prefix of "Germany" — so both sides resolve to a country first.
#
# Names ISO 3166 records differently from the way the index spells them. Kept as
# an explicit list rather than reached for by fuzzy search: a wrongly resolved
# country quietly demotes a good match.
_COUNTRY_ALIASES = {
    "russia": "RU",
    "turkey": "TR",
    "palestine": "PS",
    # ISO 3166 knows one country here and it is GB. The index's own flag code
    # spells it "UK", and a fencer writes whichever of these they think of;
    # none of them may read as a different country from the others.
    "uk": "GB",
    "great britain": "GB",
    "england": "GB",
    "scotland": "GB",
    "wales": "GB",
    "northern ireland": "GB",
}

# The three-letter codes of sport (IOC, FIE) that ISO 3166 spells otherwise:
# Germany is GER on a scoresheet and DEU in ISO. A code ISO gives to another
# country is left out, so BRN stays Brunei and is not Bahrain.
_SPORTING_CODES = {
    "alg": "DZ",
    "ang": "AO",
    "ant": "AG",
    "aru": "AW",
    "asa": "AS",
    "bah": "BS",
    "ban": "BD",
    "bar": "BB",
    "ber": "BM",
    "bhu": "BT",
    "biz": "BZ",
    "bot": "BW",
    "bru": "BN",
    "bul": "BG",
    "bur": "BF",
    "cam": "KH",
    "cay": "KY",
    "cgo": "CG",
    "cha": "TD",
    "chi": "CL",
    "crc": "CR",
    "cro": "HR",
    "den": "DK",
    "esa": "SV",
    "fij": "FJ",
    "gam": "GM",
    "gbs": "GW",
    "geq": "GQ",
    "ger": "DE",
    "gre": "GR",
    "grn": "GD",
    "gua": "GT",
    "gui": "GN",
    "hai": "HT",
    "hon": "HN",
    "ina": "ID",
    "iri": "IR",
    "isv": "VI",
    "ivb": "VG",
    "ksa": "SA",
    "kuw": "KW",
    "lat": "LV",
    "lba": "LY",
    "les": "LS",
    "lib": "LB",
    "mad": "MG",
    "mas": "MY",
    "maw": "MW",
    "mgl": "MN",
    "mon": "MC",
    "mri": "MU",
    "mtn": "MR",
    "mya": "MM",
    "nca": "NI",
    "ned": "NL",
    "nep": "NP",
    "ngr": "NG",
    "nig": "NE",
    "oma": "OM",
    "par": "PY",
    "phi": "PH",
    "ple": "PS",
    "por": "PT",
    "pur": "PR",
    "rsa": "ZA",
    "sam": "WS",
    "sey": "SC",
    "sin": "SG",
    "skn": "KN",
    "slo": "SI",
    "sol": "SB",
    "sri": "LK",
    "sud": "SD",
    "sui": "CH",
    "tan": "TZ",
    "tga": "TO",
    "tog": "TG",
    "tpe": "TW",
    "uae": "AE",
    "uru": "UY",
    "van": "VU",
    "vie": "VN",
    "vin": "VC",
    "zam": "ZM",
    "zim": "ZW",
}


def iso_alpha2(text: str) -> str | None:
    """The text as the alpha-2 code of an ISO 3166-1 country, upper-cased, or
    None where it is not one. Strict, unlike `country_code`: this is for a
    value chosen from the list of countries, not a spelling to be read."""
    code = text.strip().upper()
    if len(code) != 2 or pycountry.countries.get(alpha_2=code) is None:
        return None
    return code


def country_code(text: str | None) -> str | None:
    """The ISO 3166 alpha-2 of a country named in any vocabulary — either code,
    a sporting code, English name, or official name — or None where the text names no country we
    can identify.

    Two characters, the vocabulary registrations are written in.
    """
    if not text or not text.strip():
        return None
    folded = fold(text).strip()
    for candidate in (text.strip(), folded):
        try:
            return pycountry.countries.lookup(candidate).alpha_2
        except LookupError:
            pass
    return _COUNTRY_ALIASES.get(folded) or _SPORTING_CODES.get(folded)


def sporting_code(text: str | None) -> str | None:
    """The three letters sport knows a country by — GER, not DEU — or None
    where the text names no country we can identify."""
    code = country_code(text)
    if code is None:
        return None
    sporting = next((own for own, iso in _SPORTING_CODES.items() if iso == code), None)
    if sporting is not None:
        return sporting.upper()
    country = pycountry.countries.get(alpha_2=code)
    return country.alpha_3 if country is not None else None


def profile_nationality(profile: HRProfile) -> str | None:
    """A profile's nationality as an account stores it: the alpha-2 code where a
    country can be read from the index's spelling, the spelling itself where
    none can (design add-signup-nationality-club D1)."""
    return country_code(profile.nationality) or profile.nationality


def rank_clubs(rows: Iterable[tuple[str | None, str | None, int]], country: str) -> list[str]:
    """The clubs of one country, most fighters first, from `(nationality, club,
    fighters)` rows in whatever spellings the index uses (spec hr-integration,
    Clubs of a country). A spelling is read as a country once, not once per
    row; a club is compared as written after trimming, and an empty one is
    nobody's club."""
    readings: dict[str, str | None] = {}
    counts: dict[str, int] = {}
    for nationality, club, fighters in rows:
        if not nationality or not club or not club.strip():
            continue
        if nationality not in readings:
            readings[nationality] = country_code(nationality)
        if readings[nationality] != country:
            continue
        name = club.strip()
        counts[name] = counts.get(name, 0) + fighters
    return sorted(counts, key=lambda name: (-counts[name], name))


def evidence_fields(profile: HRProfile | None) -> dict[str, str | None]:
    """A profile as the evidence register carries it.

    The nationality is stated as its two-letter ISO code rather than in the
    index's own English spelling: the register sits beside a claim written in
    those codes, and a reader comparing "PL" against "Poland" is reading a
    difference that is not there. Where no country can be identified the index's own words stand — a
    spelling we cannot read is still the evidence we have.
    """
    if profile is None:
        return {"hr_name": None, "hr_nationality": None, "hr_club": None}
    return {
        "hr_name": profile.name,
        "hr_nationality": country_code(profile.nationality) or profile.nationality,
        "hr_club": profile.club,
    }


def _similarity(needle: str, name_folded: str) -> float:
    """difflib ratio plus a containment bonus, so a folded substring match
    (e.g. "pascenko" in "petr pascenko") outranks a merely similar name."""
    ratio = SequenceMatcher(None, needle, name_folded).ratio()
    bonus = 0.3 if needle in name_folded else 0.0
    return ratio + bonus


def _profile(fighter: HRFighter) -> HRProfile:
    return HRProfile(
        hr_id=fighter.hr_id,
        name=fighter.name,
        nationality=fighter.nationality or None,
        club=fighter.club or None,
    )


class DbHRIndex:
    """Diacritics-insensitive, nationality-filterable, similarity-ranked
    search over the hr_fighters table."""

    def __init__(self, session: Session):
        self._session = session

    def search(self, query: str, nationality: str | None = None) -> list[HRProfile]:
        needle = fold(query.strip())
        if len(needle) < 3:
            return []
        stmt = select(HRFighter)
        if nationality:
            stmt = stmt.where(HRFighter.nationality == nationality)
        else:
            # unfiltered index can be thousands of rows; narrow to rows
            # sharing a query token before scoring every one (design D4).
            tokens = [t for t in needle.split() if t]
            stmt = stmt.where(or_(*[HRFighter.name_folded.contains(t) for t in tokens]))
        fighters = self._session.scalars(stmt).all()
        ranked = sorted(fighters, key=lambda f: _similarity(needle, f.name_folded), reverse=True)
        return [_profile(f) for f in ranked[:20]]

    def get(self, hr_id: int) -> HRProfile | None:
        fighter = self._session.get(HRFighter, hr_id)
        return _profile(fighter) if fighter else None

    def by_name_key(self, name: str) -> list[HRProfile]:
        """Every fighter carrying this name key. The substring conditions only
        narrow the scan — a token is a substring of longer names too — and the
        key comparison decides."""
        key = name_key(name)
        if not key:
            return []
        stmt = select(HRFighter)
        for token in key:
            stmt = stmt.where(HRFighter.name_folded.contains(token))
        return [_profile(f) for f in self._session.scalars(stmt) if name_key(f.name) == key]

    def nationalities(self) -> list[str]:
        rows = self._session.scalars(
            select(HRFighter.nationality)
            .where(HRFighter.nationality.isnot(None), HRFighter.nationality != "")
            .distinct()
            .order_by(HRFighter.nationality)
        )
        # the `isnot(None)` above already excluded them; the filter says so
        return [nationality for nationality in rows if nationality is not None]

    def clubs(self, country: str) -> list[str]:
        rows = self._session.execute(
            select(HRFighter.nationality, HRFighter.club, func.count()).group_by(
                HRFighter.nationality, HRFighter.club
            )
        )
        return rank_clubs(((n, c, k) for n, c, k in rows.tuples()), country)

    def count(self) -> int:
        return self._session.scalar(select(func.count(HRFighter.hr_id))) or 0


class StubHRIndex:
    """Fixture implementation for tests."""

    def __init__(self, profiles: list[HRProfile]):
        self._profiles = profiles

    def search(self, query: str, nationality: str | None = None) -> list[HRProfile]:
        needle = fold(query.strip())
        if len(needle) < 3:
            return []
        candidates = self._profiles
        if nationality:
            candidates = [p for p in candidates if p.nationality == nationality]
        else:
            tokens = [t for t in needle.split() if t]
            candidates = [p for p in candidates if any(t in fold(p.name) for t in tokens)]
        ranked = sorted(candidates, key=lambda p: _similarity(needle, fold(p.name)), reverse=True)
        return ranked[:20]

    def get(self, hr_id: int) -> HRProfile | None:
        return next((p for p in self._profiles if p.hr_id == hr_id), None)

    def by_name_key(self, name: str) -> list[HRProfile]:
        key = name_key(name)
        return [p for p in self._profiles if key and name_key(p.name) == key]

    def nationalities(self) -> list[str]:
        return sorted({p.nationality for p in self._profiles if p.nationality})

    def clubs(self, country: str) -> list[str]:
        return rank_clubs(((p.nationality, p.club, 1) for p in self._profiles), country)


STUB_PROFILES = [
    HRProfile(hr_id=10234, name="Jan Novák", nationality="CZE", club="Prague HEMA"),
    HRProfile(hr_id=8821, name="Lukas Mueller", nationality="DEU", club="Berlin Schwert"),
    HRProfile(hr_id=5567, name="Petr Svoboda", nationality="CZE", club="Brno Sword Club"),
    HRProfile(hr_id=3340, name="Anna Kowalska", nationality="POL", club="Krakow HEMA"),
    HRProfile(hr_id=7012, name="Tom Andersen", nationality="DNK", club="Koge Fencing"),
]

_stub = StubHRIndex(STUB_PROFILES)


def stub_index() -> HRIndex:
    return _stub


def get_hr_index(session: Annotated[Session, Depends(get_session)]) -> HRIndex:
    return DbHRIndex(session)
