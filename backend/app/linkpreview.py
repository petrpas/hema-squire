"""What a link-preview crawler is answered on a tournament's public address
(spec link-previews).

Caddy sends Discord's, WhatsApp's and the other preview crawlers here and
every visitor to the static application (deploy/Caddyfile). The answer is a
small HTML document: Open Graph tags for every crawler, and for Discord a
component embed — a card laid out from message components — inline in the
head (design add-link-previews D3).

Discord keeps a card as it was crawled, and a card is read weeks later. So the
card states only what the tournament's settings state — its name, date, city,
registration window as dates, capacities, logo and cover — and never anything
its registrations would change: no fill, no seats left, no "open" or "full".
The builder never reads a registration; that is the invariant, held by
construction (D4).
"""

from __future__ import annotations

import datetime
import html
import json
from collections.abc import Sequence
from zoneinfo import ZoneInfo

from app import setup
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

# component types (Discord message components)
_ACTION_ROW, _BUTTON, _SECTION, _TEXT, _THUMBNAIL, _GALLERY, _SEPARATOR, _CONTAINER = (
    1,
    2,
    9,
    10,
    11,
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


def window_line(tournament: Tournament) -> str | None:
    """The registration window as dates, or None where Squire keeps no window
    for this tournament. Never its state: a card that said "open" would still
    say so after the close (spec link-previews)."""
    if tournament.registrations_kept_by is RegistrationsKeptBy.ORGANIZER:
        return None
    closes = card_date(setup.registration_closes_on(tournament))
    if tournament.registration_opens is None:
        return t("link_preview.registration_to", LOCALE, closes=closes)
    opens = card_date(tournament.registration_opens)
    opens_at = setup.registration_opens_at(tournament)
    if tournament.registration_opens_time is None or opens_at is None:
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


def capacity_lines(tournament: Tournament, program_items: Sequence[ExtraItem]) -> list[str]:
    """One line per discipline, or on an event per capped program item, with
    what it offers — never what is taken (spec link-previews). `program_items`
    is `list_counts.metered_program_items` for an event and ignored for a
    tournament, whose card lists its disciplines only."""
    if not tournament.is_event:
        return [
            f"{discord_text(d.name)} · "
            + _count("team" if d.kind is DisciplineKind.TEAM else "fencer", d.capacity)
            for d in tournament.disciplines
        ]
    return [
        f"{discord_text(item.name)} · {_count('place', item.capacity)}"
        for item in program_items
        if item.capacity is not None
    ]


def discord_text(text: str) -> str:
    """Organizer text as Discord markdown that reads as the text itself: a
    tournament named `**Brno**` must not render bold, nor one starting with `#`
    become a heading (design D7)."""
    return "".join(f"\\{c}" if c in _DISCORD_MARKDOWN else c for c in text)


def _image_url(tournament: Tournament, kind: str) -> str:
    return f"{settings.public_base_url}/api/tournaments/{tournament.slug}/{kind}"


def _payload(
    tournament: Tournament,
    name: str,
    facts: Sequence[str],
    lines: Sequence[str],
) -> dict[str, object]:
    heading_text = "\n".join([f"## {discord_text(name)}", *facts])
    heading: dict[str, object] = {"type": _TEXT, "content": heading_text}
    components: list[dict[str, object]] = []
    if tournament.has_cover_photo:
        components.append(
            {"type": _GALLERY, "items": [{"media": {"url": _image_url(tournament, "cover-photo")}}]}
        )
    if tournament.has_logo:
        # a section needs an accessory, so without a logo the heading stands
        # as a plain text display
        components.append(
            {
                "type": _SECTION,
                "components": [heading],
                "accessory": {"type": _THUMBNAIL, "media": {"url": _image_url(tournament, "logo")}},
            }
        )
    else:
        components.append(heading)
    if lines:
        components.append({"type": _SEPARATOR})
        components.append({"type": _TEXT, "content": "\n".join(lines)})
    components.append(
        {
            "type": _ACTION_ROW,
            "components": [
                {
                    "type": _BUTTON,
                    "style": _LINK_STYLE,
                    "label": t("link_preview.open_tournament", LOCALE),
                    "url": tournament_link(tournament),
                }
            ],
        }
    )
    return {"component": {"type": _CONTAINER, "components": components}}


def _serialize(payload: dict[str, object]) -> str:
    # non-ASCII as itself: a `\u` escape costs Discord six bytes against the
    # budget where UTF-8 costs two. `<` escaped so no organizer text can end
    # the <script> element the payload sits in (design D3, D6)
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def _facts(tournament: Tournament) -> list[str]:
    """The heading's lines under the name: date and city, then the window."""
    where = card_date(tournament.date)
    if tournament.city:
        where = f"{where} · {discord_text(tournament.city)}"
    window = window_line(tournament)
    return [where] if window is None else [where, window]


def component_embed(tournament: Tournament, program_items: Sequence[ExtraItem]) -> str:
    """The Discord card's payload, serialized, at most PAYLOAD_BUDGET bytes.

    Over budget, list lines go from the end and the last line states how many
    went; the name, date, city, window and link are never dropped. Only a name
    long enough to fill the budget alone is cut, which the field's 200
    characters cannot reach — the branch makes the function total (D6)."""
    facts = _facts(tournament)
    all_lines = capacity_lines(tournament, program_items)
    name = tournament.display_name
    kept = len(all_lines)
    while True:
        lines = all_lines[:kept]
        if kept < len(all_lines):
            lines = [*lines, t("link_preview.and_more", LOCALE, count=len(all_lines) - kept)]
        text = _serialize(_payload(tournament, name, facts, lines))
        if len(text.encode()) <= PAYLOAD_BUDGET:
            return text
        if kept > 0:
            kept -= 1
        elif all_lines:
            # even "and N more" alone does not fit: drop the list entirely
            all_lines = []
        elif len(name) > 1:
            name = name[: max(len(name) - 50, 1)]
        else:
            # nothing left to give; unreachable with the fields' own limits
            return text


def _og_description(tournament: Tournament) -> str:
    where = card_date(tournament.date)
    if tournament.city:
        where = f"{where} · {tournament.city}"
    window = window_line(tournament)
    return where if window is None else f"{where} · {window}"


def card_document(tournament: Tournament, program_items: Sequence[ExtraItem]) -> str:
    """The whole answer for a public tournament: Open Graph tags carrying the
    card's facts for every crawler, and Discord's component embed. Nothing
    here is read from a registration."""
    detail = tournament_link(tournament)
    # the cover where there is one, else the logo, else no image tag
    image: str | None = None
    if tournament.has_cover_photo:
        image = _image_url(tournament, "cover-photo")
    elif tournament.has_logo:
        image = _image_url(tournament, "logo")
    meta = [
        ("property", "og:title", tournament.display_name),
        ("property", "og:description", _og_description(tournament)),
        ("property", "og:url", detail),
        ("property", "og:type", "website"),
        ("property", "og:site_name", APP_NAME),
    ]
    if image is not None:
        meta.append(("property", "og:image", image))
    meta.append(
        (
            "name",
            "twitter:card",
            "summary_large_image" if tournament.has_cover_photo else "summary",
        )
    )
    tags = "\n".join(
        f'<meta {attr}="{key}" content="{html.escape(value, quote=True)}">'
        for attr, key, value in meta
    )
    name = html.escape(tournament.display_name)
    return (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{name}</title>\n{tags}\n"
        '<script id="discord:component-embed" type="application/json">'
        f"{component_embed(tournament, program_items)}</script>\n"
        f'</head>\n<body><p><a href="{html.escape(detail, quote=True)}">{name}</a></p></body>\n'
        "</html>\n"
    )
