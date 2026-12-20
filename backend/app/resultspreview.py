"""What a link-preview crawler is answered on a tournament's results address
(spec results-previews).

Caddy sends the crawlers asking for `/t/{slug}/results[/{discipline}]` here,
query and all, and every other path below a tournament to the tournament's
card (app.linkpreview, deploy/Caddyfile). The card is built from the answer
the public Výsledky tab gets, `public_results`, and nothing else, so it can
state nothing that tab does not (design add-results-previews D2).

A query of `club` and `team` values narrows the card to one's own: the podium
always, then what the filter keeps, with `…` where rows are left out (D4).
Discord keeps a card as it was crawled, so the card says when it was built.
"""

from __future__ import annotations

import datetime
import html
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal, NamedTuple
from urllib.parse import quote
from zoneinfo import ZoneInfo

from app.board.schemas import ResultDisciplineOut, ResultEntryOut, ResultsOut
from app.config import settings
from app.i18n import t
from app.linkpreview import (
    ACTION_ROW,
    APP_NAME,
    COMPONENT_BUDGET,
    CONTAINER,
    LOCALE,
    PAYLOAD_BUDGET,
    SEPARATOR,
    TEXT,
    card_date,
    component_count,
    count_text,
    discord_text,
    link_button,
    serialize,
)
from app.models import Tournament
from app.nameranking import normalise

# what stands for rows left out between two listed rows, or after the last
GAP = "…"

# the rows every filtered card lists, and the rows whose name is written
# strong, as the public results write them (spec board-publication)
_PODIUM = 3
_STRONG = 4

# A space as wide as a digit. Discord sets the card in proportional type and
# has no columns; its digits are of one width, so a place padded with these to
# the longest place listed puts every flag and name under the one above (owner,
# 2026-12-20).
FIGURE_SPACE = "\u2007"

# The podium's places as medals, the one emoji besides a flag the card carries
# (spec design-system, the Discord results card's carve-out). Rows sharing a
# place share its medal. Not padded: a medal is no digit.
MEDALS = {1: "\U0001f947", 2: "\U0001f948", 3: "\U0001f949"}

# The filter line echoes the query, which the crawler's paster wrote; it may
# not grow past what leaves room for the rows, nor be dropped (spec
# results-previews, The results card fits Discord's limits).
_FILTER_LINE_MAX = 150

Parameter = Literal["club", "team"]


def _fold(text: str) -> str:
    """Text as the filter compares it: case and diacritics gone, punctuation
    and runs of space one space (nameranking.normalise), so `KHŠ  Ostrava`
    and `khs ostrava` meet."""
    return " ".join(normalise(text))


@dataclass(frozen=True)
class Filter:
    """The query's `club` and `team` values, in the order the query gave them.
    Any other parameter never reaches it, so `&v=2` changes nothing."""

    values: tuple[tuple[Parameter, str], ...] = ()
    _folded: tuple[tuple[Parameter, str], ...] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        # a value folding to nothing would occur within every text: it is as
        # empty as an empty one, and ignored with it
        folded = tuple((name, _fold(value)) for name, value in self.values)
        object.__setattr__(self, "_folded", tuple((n, v) for n, v in folded if v))

    @classmethod
    def of(cls, pairs: Sequence[tuple[str, str]]) -> Filter:
        """The filter in a query's parameters; empty values are ignored."""
        kept: list[tuple[Parameter, str]] = []
        for name, value in pairs:
            text = value.strip()
            if not text:
                continue
            if name == "club":
                kept.append(("club", text))
            elif name == "team":
                kept.append(("team", text))
        return cls(tuple(kept))

    @property
    def given(self) -> bool:
        return bool(self._folded)

    def keeps(self, entry: ResultEntryOut, team: bool) -> bool:
        """Whether any value of any parameter keeps the row. `club` reads an
        individual's club, or a team's own club and its members'; `team`
        reads a team's name and keeps no individual."""
        clubs = [entry.club or ""]
        if team:
            clubs += [str(member.get("club") or "") for member in entry.members or []]
        folded_clubs = [_fold(club) for club in clubs if club]
        name = _fold(entry.name) if team else None
        for parameter, value in self._folded:
            if parameter == "club" and any(value in club for club in folded_clubs):
                return True
            if parameter == "team" and name is not None and value in name:
                return True
        return False

    def line(self) -> str:
        """`Filter: ostrava, duelanti`, the values as the query wrote them."""
        values = ", ".join(value for _, value in self.values)
        if len(values) > _FILTER_LINE_MAX:
            values = values[:_FILTER_LINE_MAX].rstrip() + GAP
        return t("link_preview.filter", LOCALE, values=discord_text(values))


# A listing: indices into a standing, in its order, and None where a `…`
# stands for the rows left out there.
Listing = list[int | None]


def listing(
    discipline: ResultDisciplineOut, query: Filter, *, podium_only: bool = False
) -> Listing:
    """The rows a card lists of one discipline (design D4): every row without
    a filter, or the podium alone on the tournament's card; with a filter the
    podium, however many share its places, and every row the filter keeps."""
    standing = discipline.standing
    if query.given:
        kept = [
            i
            for i, entry in enumerate(standing)
            if entry.place <= _PODIUM or query.keeps(entry, discipline.team)
        ]
    elif podium_only:
        kept = [i for i, entry in enumerate(standing) if entry.place <= _PODIUM]
    else:
        kept = list(range(len(standing)))
    lines: Listing = []
    for i in kept:
        if lines and lines[-1] != i - 1:
            lines.append(None)
        lines.append(i)
    if kept and kept[-1] < len(standing) - 1:
        lines.append(None)
    return lines


def flag(entry: ResultEntryOut, *, markdown: bool = True) -> str:
    """The nationality as the card states it: the country's flag emoji, two
    regional indicators built from its alpha-2 (D5); Russia as `rus`, since an
    emoji cannot be greyscale (spec design-system); a nationality no country
    is read from as written; and nothing for none."""
    country = entry.country
    if country == "RU":
        return "rus"
    if country is not None and len(country) == 2 and country.isascii() and country.isupper():
        return "".join(chr(0x1F1E6 + ord(letter) - ord("A")) for letter in country)
    if entry.nationality:
        return discord_text(entry.nationality) if markdown else entry.nationality
    return ""


def row(entry: ResultEntryOut, team: bool, *, markdown: bool = True, width: int = 0) -> str:
    """One row: place, flag, name, ` · club`; a team's row place and name only,
    whatever the source carried (spec results-previews). Places 1–3 are
    their medals; a later place is padded to `width` digits. The name of
    places 1–4 is strong, the place never, so that a strong digit's extra
    width cannot push its flag out of line."""
    text = discord_text if markdown else str
    name = text(entry.name)
    medal = MEDALS.get(entry.place)
    if medal is not None:
        place = medal
    elif markdown:
        # the full stop escaped: `14. Jan` at a line's start is an ordered
        # list to Discord, which would renumber the places it reads
        place = FIGURE_SPACE * (width - len(str(entry.place))) + f"{entry.place}\\."
    else:
        place = f"{entry.place}."
    if markdown and entry.place <= _STRONG:
        name = f"**{name}**"
    parts = [place]
    if not team:
        nationality = flag(entry, markdown=markdown)
        if nationality:
            parts.append(nationality)
    parts.append(name)
    line = " ".join(parts)
    if not team and entry.club:
        line = f"{line} · {text(entry.club)}"
    return line


@dataclass
class _Block:
    """One discipline on the card and what the cut has taken from its end."""

    discipline: ResultDisciplineOut
    lines: Listing
    dropped: int = 0

    def rows(self) -> int:
        return sum(1 for line in self.lines if line is not None)

    def drop_one(self) -> None:
        """The last listed row goes; a `…` left at the end goes with it, the
        `and N more` line standing in its place (D6)."""
        while self.lines and self.lines[-1] is None:
            self.lines.pop()
        if self.lines:
            self.lines.pop()
            self.dropped += 1
        while self.lines and self.lines[-1] is None:
            self.lines.pop()

    def text(self, *, titled: bool) -> str:
        team = self.discipline.team
        out = [f"**{discord_text(self.discipline.name)}**"] if titled else []
        standing = self.discipline.standing
        # padded to the longest place this block lists, as cut
        width = max((len(str(standing[i].place)) for i in self.lines if i is not None), default=0)
        out += [GAP if i is None else row(standing[i], team, width=width) for i in self.lines]
        if self.dropped:
            out.append(t("link_preview.and_more", LOCALE, count=self.dropped))
        return "\n".join(out)


def time_line(tournament: Tournament, now: datetime.datetime) -> str:
    """When the card was built, in the tournament's zone and the zone's
    abbreviation in force then: `As of 20.12.2026 at 18:30 CET` (D7)."""
    local = now.astimezone(ZoneInfo(tournament.timezone))
    return t(
        "link_preview.as_of",
        LOCALE,
        date=card_date(local.date()),
        time=local.strftime("%H:%M"),
        zone=local.strftime("%Z"),
    )


def results_link(tournament: Tournament, discipline: str | None) -> str:
    """The public results the button leads to, never carrying the filter
    (frontend route `results`)."""
    base = f"{settings.public_base_url}/t/{quote(tournament.slug, safe='')}/results"
    return f"{base}/{quote(discipline, safe='')}" if discipline is not None else base


def _heading(tournament: Tournament, discipline_name: str | None) -> list[str]:
    lines = [f"## {discord_text(tournament.display_name)}"]
    if discipline_name is not None:
        lines.append(discord_text(discipline_name))
    return lines


def _container(components: list[dict[str, object]], button: str) -> dict[str, object]:
    components.append(
        {
            "type": ACTION_ROW,
            "components": [link_button(t("link_preview.open_results", LOCALE), button)],
        }
    )
    return {"component": {"type": CONTAINER, "components": components}}


def _fits(payload: dict[str, object]) -> str | None:
    text = serialize(payload)
    component = payload["component"]
    if len(text.encode()) > PAYLOAD_BUDGET:
        return None
    if not isinstance(component, dict) or component_count(component) > COMPONENT_BUDGET:
        return None
    return text


def standings_embed(
    tournament: Tournament,
    disciplines: Sequence[ResultDisciplineOut],
    discipline: str | None,
    query: Filter,
    now: datetime.datetime,
) -> str:
    """The Discord card listing standings, serialized, within PAYLOAD_BUDGET
    bytes and COMPONENT_BUDGET components (spec results-previews).

    One text display per discipline, so a row costs bytes and no component.
    Over either limit, rows go from the end, the last discipline's first, and
    a discipline left with no row goes whole; the heading, the filter and time
    lines and the button never go (D6)."""
    titled = discipline is None
    blocks = [
        _Block(d, listing(d, query, podium_only=titled and not query.given)) for d in disciplines
    ]
    heading = _heading(tournament, disciplines[0].name if not titled and disciplines else None)
    standings = t("link_preview.final_standings", LOCALE)
    if len(disciplines) == 1:
        # one discipline: its field size, its placed rows whatever the filter
        # keeps; across several, one number would count a person twice
        only = disciplines[0]
        standings += f" — {count_text('team' if only.team else 'fencer', len(only.standing))}"
    heading.append(standings)
    footer = [query.line()] if query.given else []
    footer.append(time_line(tournament, now))
    dropped_disciplines = 0
    while True:
        components: list[dict[str, object]] = [
            {"type": TEXT, "content": "\n".join(heading)},
            {"type": SEPARATOR},
        ]
        components += [{"type": TEXT, "content": b.text(titled=titled)} for b in blocks]
        if dropped_disciplines:
            key = "and_more_discipline" if dropped_disciplines == 1 else "and_more_disciplines"
            components.append(
                {
                    "type": TEXT,
                    "content": t(f"link_preview.{key}", LOCALE, count=dropped_disciplines),
                }
            )
        components.append({"type": TEXT, "content": "\n".join(f"-# {line}" for line in footer)})
        payload = _container(components, results_link(tournament, discipline))
        text = _fits(payload)
        if text is not None:
            return text
        last = blocks[-1] if blocks else None
        if last is None or (last.rows() == 0 and len(blocks) == 1):
            # nothing left to give; unreachable with the fields' own limits
            # and the filter line's cap
            return serialize(payload)
        last.drop_one()
        if last.rows() == 0 and len(blocks) > 1:
            blocks.pop()
            dropped_disciplines += 1


def not_yet_embed(tournament: Tournament, discipline_name: str | None, button: str) -> str:
    """The card for results not published: the names and one sentence, nothing
    of the standing nor of whether a source exists (spec results-previews)."""
    components: list[dict[str, object]] = [
        {"type": TEXT, "content": "\n".join(_heading(tournament, discipline_name))},
        {"type": TEXT, "content": t("link_preview.results_not_yet", LOCALE)},
    ]
    return serialize(_container(components, button))


class Answer(NamedTuple):
    """The document, and whether it lists a standing. One that does not is the
    not-yet card, which Discord should crawl afresh once results publish."""

    document: str
    listed: bool


def _document(title: str, description: str, url: str, embed: str) -> str:
    meta = [
        ("property", "og:title", title),
        ("property", "og:description", description),
        ("property", "og:url", url),
        ("property", "og:type", "website"),
        ("property", "og:site_name", APP_NAME),
        ("name", "twitter:card", "summary"),
    ]
    tags = "\n".join(
        f'<meta {attr}="{key}" content="{html.escape(value, quote=True)}">'
        for attr, key, value in meta
    )
    name = html.escape(title)
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{name}</title>\n{tags}\n"
        '<script id="discord:component-embed" type="application/json">'
        f"{embed}</script>\n"
        f'</head>\n<body><p><a href="{html.escape(url, quote=True)}">{name}</a></p></body>\n'
        "</html>\n"
    )


def _description(blocks: Sequence[tuple[ResultDisciplineOut, Listing]], titled: bool) -> str:
    """The listed rows joined by ` · `, flags as on the card, as plain text."""
    parts: list[str] = []
    for discipline, lines in blocks:
        rows = [
            GAP if i is None else row(discipline.standing[i], discipline.team, markdown=False)
            for i in lines
        ]
        text = " · ".join(rows)
        parts.append(f"{discipline.name}: {text}" if titled else text)
    return " · ".join(parts)


def results_document(
    tournament: Tournament,
    results: ResultsOut,
    discipline: str | None,
    query: Filter,
    now: datetime.datetime,
) -> Answer:
    """The whole answer on a public tournament's results address: one
    discipline's card where `discipline` names one, the tournament's card of
    every published discipline where it is None, and the not-yet card where
    nothing published answers. Everything listed is read from `results`."""
    url = results_link(tournament, discipline)
    if discipline is None:
        shown = list(results.disciplines)
        title = tournament.display_name
    else:
        shown = [d for d in results.disciplines if d.slug == discipline]
        title = f"{tournament.display_name} · {shown[0].name}" if shown else tournament.display_name
    if not shown:
        # an unpublished discipline is named as the organizer named it; a
        # slug naming no discipline is not echoed back
        named = next((d.name for d in tournament.disciplines if d.slug == discipline), None)
        if named is not None:
            title = f"{tournament.display_name} · {named}"
        else:
            url = results_link(tournament, None)
        sentence = t("link_preview.results_not_yet", LOCALE)
        embed = not_yet_embed(tournament, named, url)
        return Answer(_document(title, sentence, url, embed), listed=False)
    titled = discipline is None
    listings = [(d, listing(d, query, podium_only=titled and not query.given)) for d in shown]
    embed = standings_embed(tournament, shown, discipline, query, now)
    return Answer(_document(title, _description(listings, titled), url, embed), listed=True)
