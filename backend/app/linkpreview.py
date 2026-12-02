"""What a link-preview crawler is answered on a tournament's public address
(spec link-previews).

Caddy sends Discord's, WhatsApp's and the other preview crawlers here and
every visitor to the static application (deploy/Caddyfile). The answer is a
small HTML document: Open Graph tags for every crawler, and for Discord a
component embed — a card laid out from message components — inline in the
head (design add-link-previews D3).

Discord keeps a card as it was crawled, and a card is read weeks later. So the
card states only what the tournament's settings state — its name, subtitle,
date, city, registration window as dates, capacities, and an image of its cover
(app.cover) — and never anything its registrations would change: no fill, no
seats left, no "open" or "full". The builder never reads a registration; that
is the invariant, held by construction (D4). The clock enters once, as an
explicit `now`, to leave out an opening already past.
"""

from __future__ import annotations

import datetime
import html
import json
from collections.abc import Sequence
from dataclasses import dataclass
from urllib.parse import quote
from zoneinfo import ZoneInfo

from app import cover, setup
from app.config import settings
from app.emails import tournament_link
from app.i18n import t
from app.models import DisciplineKind, ExtraItem, RegistrationsKeptBy, Tournament

# the card is English whatever the tournament's language, as every page is for
# a visitor without an account (spec localization)
LOCALE = "en"
APP_NAME = "HEMA Squire"

# Discord's ceiling for the embed payload, escape sequences counted at full
# length (design D6)
PAYLOAD_BUDGET = 3000

# Discord's ceiling on components in one embed, the container included
COMPONENT_BUDGET = 40

# component types (Discord message components). No thumbnail: Discord sets a
# section's thumbnail at the heading's side, and the logo belongs at the centre
# of the cover image. A section carries each capacity row instead, its name at
# the left and its link at the right (owner, 2026-12-02).
_ACTION_ROW, _BUTTON, _SECTION, _TEXT, _GALLERY, _SEPARATOR, _CONTAINER = (
    1,
    2,
    9,
    10,
    12,
    14,
    17,
)
_LINK_STYLE = 5

# What a draft, a cancelled tournament and an unknown slug are all answered
# with. A constant, so that the three cannot be told apart by anything the
# code might add for one of them (design D8).
NOT_FOUND_DOCUMENT = (
    '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
    f"<title>{APP_NAME}</title>\n</head>\n<body></body>\n</html>\n"
)

# punctuation Discord's markdown gives a meaning to somewhere: emphasis,
# spoilers, code, headings, quotes, lists, masked links, and the <…> of
# mentions and timestamps. A backslash before any of them shows it as itself.
_DISCORD_MARKDOWN = frozenset("\\*_~`|>#-[]()<")


def card_date(day: datetime.date) -> str:
    """A date as the card writes it: day, month, year in numbers, full stops,
    no spaces and no leading zeros — `6.9.2028`. Spelled by hand because no
    locale writes it without spaces (design D5)."""
    return f"{day.day}.{day.month}.{day.year}"


def window_line(tournament: Tournament, now: datetime.datetime) -> str | None:
    """The registration window as dates, or None where Squire keeps no window
    for this tournament. Never its state: a card that said "open" would still
    say so after the close (spec link-previews).

    An opening already past at `now` is left out, since once registration has
    opened only its end is news (owner, 2026-12-02). That cannot age either: an
    opening that has passed stays passed."""
    if tournament.registrations_kept_by is RegistrationsKeptBy.ORGANIZER:
        return None
    closes = card_date(setup.registration_closes_on(tournament))
    opens_at = setup.registration_opens_at(tournament)
    if tournament.registration_opens is None or opens_at is None or opens_at <= now:
        return t("link_preview.registration_to", LOCALE, closes=closes)
    opens = card_date(tournament.registration_opens)
    if tournament.registration_opens_time is None:
        return t("link_preview.registration_from_to", LOCALE, opens=opens, closes=closes)
    # the hour the organizer named and the zone in force at that instant,
    # CEST in summer and CET in winter, as the detail page writes it
    local = opens_at.astimezone(ZoneInfo(tournament.timezone))
    return t(
        "link_preview.registration_from_at_to",
        LOCALE,
        opens=opens,
        time=local.strftime("%H:%M"),
        zone=local.strftime("%Z"),
        closes=closes,
    )


def _count(unit: str, count: int) -> str:
    key = f"link_preview.{unit}" if count == 1 else f"link_preview.{unit}s"
    return t(key, LOCALE, count=count)


@dataclass(frozen=True)
class CapacityRow:
    """One row of the card's list: a discipline or program item as the
    organizer named it, what it offers, and the roster its link leads to."""

    name: str
    capacity: str
    roster: str


def capacity_rows(tournament: Tournament, program_items: Sequence[ExtraItem]) -> list[CapacityRow]:
    """One row per discipline, or on an event per capped program item, with
    what it offers — never what is taken (spec link-previews) — and the
    address of its roster, where its link leads (frontend routes `entrants`,
    `entrantsEvent`). `program_items` is `list_counts.metered_program_items`
    for an event and ignored for a tournament, whose card lists its
    disciplines only."""
    rosters = f"{settings.public_base_url}/t/{tournament.slug}/entrants"
    if not tournament.is_event:
        return [
            CapacityRow(
                d.name,
                _count("team" if d.kind is DisciplineKind.TEAM else "fencer", d.capacity),
                f"{rosters}/{quote(d.slug, safe='')}",
            )
            for d in tournament.disciplines
        ]
    return [
        CapacityRow(item.name, _count("place", item.capacity), f"{rosters}/events/{item.id}")
        for item in program_items
        if item.capacity is not None
    ]


def discord_text(text: str) -> str:
    """Organizer text as Discord markdown that reads as the text itself: a
    tournament named `**Brno**` must not render bold, nor one starting with `#`
    become a heading (design D7)."""
    return "".join(f"\\{c}" if c in _DISCORD_MARKDOWN else c for c in text)


def image_url(tournament: Tournament) -> str:
    """The cover image's address: `preview.png`, or `preview.jpg` over a photo
    (app.cover.image_format), versioned by what it shows so that Discord,
    which keeps an image by its address, fetches a changed cover afresh."""
    name = f"preview.{cover.image_format(tournament)}"
    version = cover.image_version(tournament)
    return f"{settings.public_base_url}/api/tournaments/{tournament.slug}/{name}?v={version}"


def _link(label: str, url: str) -> dict[str, object]:
    return {"type": _BUTTON, "style": _LINK_STYLE, "label": label, "url": url}


def _payload(
    tournament: Tournament,
    name: str,
    facts: Sequence[str],
    rows: Sequence[CapacityRow],
    more: int,
) -> dict[str, object]:
    heading_text = "\n".join([f"## {discord_text(name)}", *facts])
    components: list[dict[str, object]] = []
    # the cover leads where there is one worth showing (app.cover.has_image)
    if cover.has_image(tournament):
        components.append({"type": _GALLERY, "items": [{"media": {"url": image_url(tournament)}}]})
    components.append({"type": _TEXT, "content": heading_text})
    if rows or more:
        components.append({"type": _SEPARATOR})
    # the name at the left, the capacity at the right as a link to the roster:
    # Discord sets a section's accessory at its right edge, which no spacing
    # in its proportional text could do
    components.extend(
        {
            "type": _SECTION,
            "components": [{"type": _TEXT, "content": discord_text(row.name)}],
            "accessory": _link(row.capacity, row.roster),
        }
        for row in rows
    )
    if more:
        components.append(
            {"type": _TEXT, "content": t("link_preview.and_more", LOCALE, count=more)}
        )
    components.append(
        {
            "type": _ACTION_ROW,
            "components": [
                _link(t("link_preview.open_event", LOCALE), tournament_link(tournament))
            ],
        }
    )
    return {"component": {"type": _CONTAINER, "components": components}}


def _component_count(component: dict[str, object]) -> int:
    """Every component in the tree, accessories included, as Discord counts
    them against COMPONENT_BUDGET. Gallery items and media are not components."""
    children = component.get("components")
    accessory = component.get("accessory")
    count = 1
    if isinstance(children, list):
        count += sum(_component_count(child) for child in children if isinstance(child, dict))
    if isinstance(accessory, dict):
        count += _component_count(accessory)
    return count


def _serialize(payload: dict[str, object]) -> str:
    # non-ASCII as itself: a `\u` escape costs Discord six bytes against the
    # budget where UTF-8 costs two. `<` escaped so no organizer text can end
    # the <script> element the payload sits in (design D3, D6)
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def _facts(tournament: Tournament, now: datetime.datetime, *, markdown: bool) -> list[str]:
    """The lines under the name: the subtitle where set, date and city, then
    the window. Escaped for Discord's markdown where `markdown` says so."""
    text = discord_text if markdown else str
    lines = [text(tournament.subtitle)] if tournament.subtitle else []
    where = card_date(tournament.date)
    if tournament.city:
        where = f"{where} · {text(tournament.city)}"
    lines.append(where)
    window = window_line(tournament, now)
    if window is not None:
        lines.append(window)
    return lines


def component_embed(
    tournament: Tournament, program_items: Sequence[ExtraItem], now: datetime.datetime
) -> str:
    """The Discord card's payload, serialized: at most PAYLOAD_BUDGET bytes and
    COMPONENT_BUDGET components.

    Over either, rows go from the end and a last line states how many went;
    the name, subtitle, date, city, window and link are never dropped. Each
    row costs three components, so a long list is cut at about eleven rows
    even when its bytes would fit. Only a name long enough to fill the budget
    alone is cut, which the field's 200 characters cannot reach — the branch
    makes the function total (D6)."""
    facts = _facts(tournament, now, markdown=True)
    all_rows = capacity_rows(tournament, program_items)
    name = tournament.display_name
    kept = len(all_rows)
    while True:
        payload = _payload(tournament, name, facts, all_rows[:kept], len(all_rows) - kept)
        text = _serialize(payload)
        component = payload["component"]
        fits = len(text.encode()) <= PAYLOAD_BUDGET
        if fits and isinstance(component, dict) and _component_count(component) <= COMPONENT_BUDGET:
            return text
        if kept > 0:
            kept -= 1
        elif all_rows:
            # even "and N more" alone does not fit: drop the list entirely
            all_rows = []
        elif len(name) > 1:
            name = name[: max(len(name) - 50, 1)]
        else:
            # nothing left to give; unreachable with the fields' own limits
            return text


def card_document(
    tournament: Tournament, program_items: Sequence[ExtraItem], now: datetime.datetime
) -> str:
    """The whole answer for a public tournament: Open Graph tags carrying the
    card's facts for every crawler, and Discord's component embed. Nothing
    here is read from a registration."""
    detail = tournament_link(tournament)
    meta = [
        ("property", "og:title", tournament.display_name),
        ("property", "og:description", " · ".join(_facts(tournament, now, markdown=False))),
        ("property", "og:url", detail),
        ("property", "og:type", "website"),
        ("property", "og:site_name", APP_NAME),
    ]
    if cover.has_image(tournament):
        meta += [
            ("property", "og:image", image_url(tournament)),
            ("property", "og:image:width", str(cover.WIDTH)),
            ("property", "og:image:height", str(cover.HEIGHT)),
            ("name", "twitter:card", "summary_large_image"),
        ]
    else:
        meta.append(("name", "twitter:card", "summary"))
    tags = "\n".join(
        f'<meta {attr}="{key}" content="{html.escape(value, quote=True)}">'
        for attr, key, value in meta
    )
    name = html.escape(tournament.display_name)
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{name}</title>\n{tags}\n"
        '<script id="discord:component-embed" type="application/json">'
        f"{component_embed(tournament, program_items, now)}</script>\n"
        f'</head>\n<body><p><a href="{html.escape(detail, quote=True)}">{name}</a></p></body>\n'
        "</html>\n"
    )
