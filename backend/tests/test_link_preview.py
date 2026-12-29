"""The card a link-preview crawler is answered with (spec link-previews): built
from the tournament's settings and never its registrations, English, dates
written `15.7.2028` with an opening already past left out, capacities and
never fill, the cover image leading it, inside Discord's limits, organizer text
kept as text, and nothing at all for a tournament the public may not see."""

import json
import re
from datetime import UTC, date, datetime, time, timedelta

from app.config import settings
from app.cover import image_version
from app.linkpreview import (
    PAYLOAD_BUDGET,
    CapacityRow,
    capacity_rows,
    card_document,
    component_embed,
    window_line,
)
from app.models import (
    Discipline,
    DisciplineKind,
    ExtraCategory,
    ExtraItem,
    RegistrationsKeptBy,
    Tournament,
)
from tests.conftest import publish, set_features, today_utc

ALLOWED_TYPES = {1, 2, 9, 10, 11, 12, 14, 17}
# the moment every card in these tests is built at: fixed, so no window line
# expires with the calendar
NOW = datetime(2026, 12, 2, 12, 0, tzinfo=UTC)
BUTTON_KEYS = {"type", "style", "label", "url"}


def cup(disciplines: list[tuple[str, DisciplineKind, int]] | None = None, **fields) -> Tournament:
    tournament = Tournament(
        slug="brno-open-2028",
        display_name="Brno Open 2028",
        date=date(2028, 9, 6),
        city="Brno",
        timezone="Europe/Prague",
        registrations_kept_by=RegistrationsKeptBy.SQUIRE,
        registration_opens=None,
        registration_opens_time=None,
        registration_closes=None,
        logo_mime=None,
        logo_tint=None,
        cover_photo_mime=None,
        cover_tint=None,
        subtitle=None,
        short_code=None,
    )
    if disciplines is None:
        disciplines = [("Longsword", DisciplineKind.INDIVIDUAL, 48)]
    tournament.disciplines = [
        Discipline(name=name, slug=name.lower().replace(" ", "-"), kind=kind, capacity=capacity)
        for name, kind, capacity in disciplines
    ]
    for field, value in fields.items():
        setattr(tournament, field, value)
    return tournament


def payload(tournament: Tournament, items: list[ExtraItem] | None = None) -> dict:
    return json.loads(component_embed(tournament, items or [], NOW))


def walk(component: dict):
    yield component
    for child in component.get("components", []):
        yield from walk(child)
    if "accessory" in component:
        yield from walk(component["accessory"])


def texts(tournament: Tournament) -> list[str]:
    return [c["content"] for c in walk(payload(tournament)["component"]) if c["type"] == 10]


def unescape(markdown: str) -> str:
    return re.sub(r"\\([^0-9A-Za-z\s])", r"\1", markdown)


def meta(document: str, key: str) -> str | None:
    found = re.search(rf'<meta (?:property|name)="{re.escape(key)}" content="([^"]*)">', document)
    return found.group(1) if found else None


# ------------------------------------------------------------------ window


def test_opening_with_an_hour_in_summer():
    tournament = cup(
        registration_opens=date(2028, 7, 15),
        registration_opens_time=time(18, 30),
        registration_closes=date(2028, 8, 21),
    )
    assert window_line(tournament, NOW) == "Registration from 15.7.2028 at 18:30 CEST to 21.8.2028"


def test_opening_with_an_hour_in_winter():
    tournament = cup(
        registration_opens=date(2028, 1, 15),
        registration_opens_time=time(18, 30),
        registration_closes=date(2028, 8, 21),
    )
    assert window_line(tournament, NOW) == "Registration from 15.1.2028 at 18:30 CET to 21.8.2028"


def test_no_closing_date_closes_on_the_tournament_day():
    tournament = cup(registration_opens=date(2028, 7, 15))
    assert window_line(tournament, NOW) == "Registration from 15.7.2028 to 6.9.2028"


def test_no_opening_date_states_the_close_alone():
    tournament = cup(registration_closes=date(2028, 8, 21))
    assert window_line(tournament, NOW) == "Registration to 21.8.2028"


def test_an_opening_already_past_is_left_out():
    tournament = cup(
        registration_opens=date(2026, 11, 11),
        registration_opens_time=time(11, 11),
        registration_closes=date(2027, 1, 31),
    )
    assert window_line(tournament, NOW) == "Registration to 31.1.2027"
    # the same tournament crawled before its opening still names it
    before = datetime(2026, 11, 1, tzinfo=UTC)
    assert window_line(tournament, before) == (
        "Registration from 11.11.2026 at 11:11 CET to 31.1.2027"
    )


def test_an_opening_at_this_very_moment_is_past():
    tournament = cup(registration_opens=date(2026, 12, 2), registration_opens_time=time(13, 0))
    # 13:00 in Prague in December is 12:00 UTC, which is NOW
    assert window_line(tournament, NOW) == "Registration to 6.9.2028"


def test_the_subtitle_stands_under_the_name():
    tournament = cup(
        display_name="TTT 2027",
        subtitle="Team tournament of the season",
        date=date(2027, 2, 6),
        city="Praha",
        registration_closes=date(2027, 1, 31),
    )
    assert texts(tournament)[0] == (
        "## TTT 2027\nTeam tournament of the season\n6.2.2027 · Praha\nRegistration to 31.1.2027"
    )


def test_a_manual_tournament_has_no_window():
    tournament = cup(
        registrations_kept_by=RegistrationsKeptBy.ORGANIZER,
        registration_closes=date(2028, 8, 21),
    )
    assert window_line(tournament, NOW) is None
    assert not any("Registration" in text for text in texts(tournament))


def test_a_czech_tournament_reads_english():
    tournament = cup(
        language="cs",
        display_name="Brněnský turnaj",
        registration_closes=date(2028, 8, 21),
    )
    heading = texts(tournament)[0]
    assert heading.startswith("## Brněnský turnaj\n")
    assert "Registration to 21.8.2028" in heading
    assert payload(tournament)["component"]["components"][-1]["components"][0]["label"] == (
        "Open event"
    )


def test_the_close_passing_changes_nothing_but_its_date():
    """No state: a card taken before the close and one taken after differ only
    in the date the organizer set, never by "open" or "closed"."""
    before = NOW.date() + timedelta(days=1)
    after = NOW.date() - timedelta(days=1)
    ahead = component_embed(cup(display_name="Brno Cup", registration_closes=before), [], NOW)
    behind = component_embed(cup(display_name="Brno Cup", registration_closes=after), [], NOW)
    as_written = f"{before.day}.{before.month}.{before.year}"
    assert ahead.replace(as_written, "X") == behind.replace(
        f"{after.day}.{after.month}.{after.year}", "X"
    )
    shown = " ".join(texts(cup(display_name="Brno Cup", registration_closes=before)))
    for word in ("open", "closed", "full"):
        assert not re.search(rf"\b{word}\b", shown, re.I)


# ------------------------------------------------------------------ capacities


def test_individual_and_team_capacities():
    tournament = cup(
        [
            ("Longsword", DisciplineKind.INDIVIDUAL, 48),
            ("Longsword teams", DisciplineKind.TEAM, 8),
            ("Sabre teams", DisciplineKind.TEAM, 1),
        ]
    )
    rosters = f"{settings.public_base_url}/t/brno-open-2028/entrants"
    assert capacity_rows(tournament, []) == [
        CapacityRow("Longsword", "48 fencers", f"{rosters}/longsword"),
        CapacityRow("Longsword teams", "8 teams", f"{rosters}/longsword-teams"),
        CapacityRow("Sabre teams", "1 team", f"{rosters}/sabre-teams"),
    ]


def test_a_row_is_the_name_left_and_its_capacity_linked_right():
    """Discord sets a section's accessory at its right edge: the name in the
    section's text, the capacity as a link to the roster beside it."""
    tournament = cup([("Sabre Open", DisciplineKind.INDIVIDUAL, 24)])
    sections = [c for c in payload(tournament)["component"]["components"] if c["type"] == 9]
    assert sections == [
        {
            "type": 9,
            "components": [{"type": 10, "content": "Sabre Open"}],
            "accessory": {
                "type": 2,
                "style": 5,
                "label": "24 fencers",
                "url": f"{settings.public_base_url}/t/brno-open-2028/entrants/sabre-open",
            },
        }
    ]


def test_a_tournaments_items_stay_off_its_card():
    seminar = ExtraItem(name="Seminar", category=ExtraCategory.SEMINAR, capacity=20)
    assert [row.name for row in capacity_rows(cup(), [seminar])] == ["Longsword"]


# ------------------------------------------------------------------ Discord limits


def test_the_payload_meets_discords_structure():
    tournament = cup(
        [("Longsword", DisciplineKind.INDIVIDUAL, 48), ("Sabre", DisciplineKind.INDIVIDUAL, 32)],
        logo_mime="image/png",
        cover_photo_mime="image/jpeg",
        registration_opens=date(2028, 7, 15),
    )
    document = payload(tournament)
    assert set(document) == {"component"}
    container = document["component"]
    assert container["type"] == 17
    components = list(walk(container))
    assert len(components) <= 40
    assert {c["type"] for c in components} <= ALLOWED_TYPES
    assert [c for c in components if c["type"] == 17] == [container]
    gallery = container["components"][0]
    assert gallery["type"] == 12
    assert [item["media"]["url"] for item in gallery["items"]] == [
        f"{settings.public_base_url}/api/tournaments/brno-open-2028/preview.png"
        f"?v={image_version(tournament)}"
    ]
    assert 11 not in {c["type"] for c in components}, "no thumbnail"
    buttons = [c for c in components if c["type"] == 2]
    # one per discipline, at its row's right, and the link to the event
    assert len(buttons) == 3
    assert all(set(button) <= BUTTON_KEYS and button["style"] == 5 for button in buttons)
    assert buttons[-1]["label"] == "Open event"
    assert buttons[-1]["url"] == f"{settings.public_base_url}/t/brno-open-2028"
    assert "emoji" not in json.dumps(document)


def test_diacritics_cost_their_utf8_bytes():
    text = component_embed(cup(display_name="Šermířský turnaj Žďár"), [], NOW)
    assert "Šermířský turnaj Žďár" in text
    assert "\\u" not in text


def test_a_long_list_is_cut_and_the_essentials_kept():
    long_name = "Dlouhý meč – otevřená kategorie pro všechny šermíře bez ohledu na úroveň"
    tournament = cup(
        [(f"{long_name} {i}", DisciplineKind.INDIVIDUAL, 32) for i in range(40)],
        registration_opens=date(2028, 7, 15),
        registration_opens_time=time(18, 30),
        registration_closes=date(2028, 8, 21),
    )
    text = component_embed(tournament, [], NOW)
    assert len(text.encode()) <= PAYLOAD_BUDGET
    container = json.loads(text)["component"]
    assert len(list(walk(container))) <= 40
    heading = container["components"][0]["content"]
    assert heading == (
        "## Brno Open 2028\n6.9.2028 · Brno\nRegistration from 15.7.2028 at 18:30 CEST to 21.8.2028"
    )
    shown = [c for c in container["components"] if c["type"] == 9]
    assert shown, "some disciplines still fit"
    more = container["components"][-2]
    assert more == {"type": 10, "content": f"and {40 - len(shown)} more"}
    assert "Open event" in text


def test_a_long_list_is_cut_at_the_component_ceiling_too():
    """Three components a row: short names that fit the bytes still stop at
    Discord's forty components."""
    tournament = cup(
        [(f"D{i}", DisciplineKind.INDIVIDUAL, 8) for i in range(20)],
        logo_mime="image/png",
    )
    container = payload(tournament)["component"]
    assert len(list(walk(container))) <= 40
    shown = [c for c in container["components"] if c["type"] == 9]
    assert len(shown) == 11
    assert container["components"][-2] == {"type": 10, "content": "and 9 more"}


def test_the_image_leads_and_nothing_sits_at_the_side():
    tournament = cup(logo_mime="image/png", cover_photo_mime="image/jpeg", cover_tint="photo")
    first, *rest = payload(tournament)["component"]["components"]
    assert first["type"] == 12
    assert "/brno-open-2028/preview.jpg?v=" in first["items"][0]["media"]["url"]
    assert all(c["type"] != 11 for component in rest for c in walk(component))


# ------------------------------------------------------------------ escaping


def test_markup_in_a_name_stays_literal():
    name = "**Brno** </script><b>Open</b>"
    document = card_document(cup(display_name=name), [], NOW)
    assert document.count('<script id="discord:component-embed"') == 1
    assert document.count("</script>") == 1
    embedded = document.split('type="application/json">', 1)[1].split("</script>", 1)[0]
    # no raw "<" at all, whatever the markdown escaping did: the script element
    # cannot be ended from inside its payload
    assert "<" not in embedded
    # no logo, no image: the heading leads
    heading = json.loads(embedded)["component"]["components"][0]["content"]
    first_line = heading.split("\n")[0]
    assert "**" not in first_line.replace("\\*", "")
    assert unescape(first_line) == f"## {name}"
    assert meta(document, "og:title") == "**Brno** &lt;/script&gt;&lt;b&gt;Open&lt;/b&gt;"


# ------------------------------------------------------------------ Open Graph


def test_open_graph_carries_the_cards_facts():
    tournament = cup(
        logo_mime="image/png",
        subtitle="Season opener",
        registration_opens=date(2028, 7, 15),
        registration_closes=date(2028, 8, 21),
    )
    document = card_document(tournament, [], NOW)
    assert meta(document, "og:title") == "Brno Open 2028"
    assert meta(document, "og:description") == (
        "Season opener · 6.9.2028 · Brno · Registration from 15.7.2028 to 21.8.2028"
    )
    base = f"{settings.public_base_url}"
    assert meta(document, "og:image") == (
        f"{base}/api/tournaments/brno-open-2028/preview.png?v={image_version(tournament)}"
    )
    assert (meta(document, "og:image:width"), meta(document, "og:image:height")) == ("1200", "630")
    assert meta(document, "og:url") == f"{base}/t/brno-open-2028"
    assert meta(document, "twitter:card") == "summary_large_image"


def test_no_logo_and_no_chosen_photo_no_image():
    tournament = cup(cover_photo_mime="image/jpeg", cover_tint="blue")
    components = payload(tournament)["component"]["components"]
    assert components[0]["type"] == 10, "the heading leads"
    assert all(c["type"] != 12 for c in components)
    document = card_document(tournament, [], NOW)
    assert meta(document, "og:image") is None
    assert meta(document, "twitter:card") == "summary"


def test_a_chosen_photo_is_served_as_jpeg():
    tournament = cup(cover_photo_mime="image/jpeg", cover_tint="photo")
    document = card_document(tournament, [], NOW)
    assert meta(document, "og:image") == (
        f"{settings.public_base_url}/api/tournaments/brno-open-2028/preview.jpg"
        f"?v={image_version(tournament)}"
    )


def test_organizer_text_in_open_graph_is_not_markdown_escaped():
    document = card_document(cup(subtitle="Long-sword (open)", city="Frýdek-Místek"), [], NOW)
    description = meta(document, "og:description")
    assert description is not None
    assert description.startswith("Long-sword (open) · 6.9.2028 · Frýdek-Místek")


# ------------------------------------------------------------------ through the endpoint


def make_cup(client, organizer, *, publish_it=True):
    client.post(
        "/api/tournaments",
        json={
            "slug": "cup",
            "display_name": "Brno Open",
            "date": str(today_utc() + timedelta(days=30)),
        },
        headers=organizer,
    )
    client.patch(
        "/api/tournaments/cup",
        json={"city": "Brno", "organizers": [{"name": "Org", "link": None}]},
        headers=organizer,
    )
    client.post(
        "/api/tournaments/cup/disciplines",
        json={"slug": "LS", "weapon": "LS", "capacity": 2, "fee": 500},
        headers=organizer,
    )
    if publish_it:
        publish(client, organizer, "cup")


def preview(client, slug="cup"):
    return client.get(f"/api/tournaments/{slug}/preview")


def test_registrations_do_not_change_the_card(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer)
    first = preview(client)
    assert first.status_code == 200
    assert first.headers["content-type"].startswith("text/html")
    # two seated, which fills the discipline, and a third queued behind them
    for i in range(3):
        fencer = auth_headers(email=f"f{i}@example.com", name=f"F{i}")
        response = client.post(
            "/api/tournaments/cup/register", json={"disciplines": ["LS"]}, headers=fencer
        )
        assert response.status_code == 201, response.text
    assert preview(client).content == first.content


def test_a_draft_a_cancelled_and_an_unknown_slug_are_one_answer(client, auth_headers):
    organizer = auth_headers()
    make_cup(client, organizer, publish_it=False)
    draft = preview(client)
    unknown = preview(client, "no-such-tournament")
    publish(client, organizer, "cup")
    assert preview(client).status_code == 200
    client.post("/api/tournaments/cup/cancel", headers=organizer)
    cancelled = preview(client)

    assert draft.status_code == unknown.status_code == cancelled.status_code == 404
    assert draft.content == unknown.content == cancelled.content
    assert b"Brno" not in draft.content


def test_an_event_lists_its_capped_program_items(client, auth_headers):
    organizer = auth_headers()
    client.post(
        "/api/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": str(today_utc() + timedelta(days=30))},
        headers=organizer,
    )
    client.patch(
        "/api/tournaments/cup",
        json={"city": "Brno", "organizers": [{"name": "Org", "link": None}]},
        headers=organizer,
    )
    set_features(client, organizer, "cup", feature_extras=True)
    for name, category, capacity, listed in (
        ("Seminář", "seminar", 20, True),
        ("Workshop", "other_action", None, True),
        ("Afterparty", "afterparty", 50, True),
        # no roster for its row to lead to
        ("Ubytovna", "other_action", 30, False),
    ):
        response = client.post(
            "/api/tournaments/cup/extra-items",
            json={
                "name": name,
                "category": category,
                "price": 300,
                "capacity": capacity,
                "public_roster": listed,
            },
            headers=organizer,
        )
        assert response.status_code == 201, response.text
    publish(client, organizer, "cup")

    document = preview(client).text
    embedded = document.split('type="application/json">', 1)[1].split("</script>", 1)[0]
    rows = [
        (c["components"][0]["content"], c["accessory"]["label"], c["accessory"]["url"])
        for c in json.loads(embedded)["component"]["components"]
        if c["type"] == 9
    ]
    seminar = rows[0][2].rsplit("/", 1)[1]
    assert rows == [
        (
            "Seminář",
            "20 places",
            f"{settings.public_base_url}/t/cup/entrants/events/{seminar}",
        )
    ]
    assert seminar.isdigit()
