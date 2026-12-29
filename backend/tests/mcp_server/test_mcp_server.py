"""The MCP server over its real HTTP endpoint (spec organizer-mcp)."""

import logging

import pytest

from app.api_v1.registry import MCP_TOOLS, OPERATIONS, Effect, Tool
from tests import contract_seed
from tests.api_token_support import bearer, expire_tokens, make_token
from tests.mcp_server.mcp_support import MCP, call_tool, initialize, list_tools, rpc

TOOLS = {record.name: record for record in MCP_TOOLS.values() if isinstance(record, Tool)}


def _codes(response) -> list[str]:
    return [error["code"] for error in response.json()["errors"]]


# ---------------------------------------------------------------- the door


def test_a_token_holder_connects_lists_and_reads(client, auth_headers):
    """The spec's scenario: Claude Code connects with a live token and lists
    Squire's tools, and a read tool answers what v1 answers."""
    organizer = auth_headers()
    token = bearer(make_token(client, organizer, setup="write", data="off"))
    client.post(
        "/api/v1/tournaments",
        json={"slug": "cup", "display_name": "Cup", "date": "2099-12-05"},
        headers=token,
    )

    started = initialize(client, token)
    tools = list_tools(client, token)
    listed = call_tool(client, token, "list_tournaments")

    assert started["serverInfo"]["name"] == "Squire"
    assert started["instructions"]
    assert set(tools) == set(TOOLS)
    assert listed["isError"] is False
    assert listed["answer"] == client.get("/api/v1/tournaments", headers=token).json()


def test_the_endpoint_is_the_bare_path(client, auth_headers):
    """No redirect to a trailing slash, which a client would have to follow
    with its credentials."""
    token = bearer(make_token(client, auth_headers()))

    response = rpc(client, token, "tools/list")

    assert response.status_code == 200, response.text
    assert response.url.path == MCP


def test_no_token_is_refused_before_anything_is_listed(client):
    response = rpc(client, None, "tools/list")

    assert (response.status_code, _codes(response)) == (401, ["not_authenticated"])


def test_a_session_is_refused(client, auth_headers):
    session = auth_headers()

    response = rpc(client, session, "tools/list")

    assert (response.status_code, _codes(response)) == (401, ["token_not_accepted"])
    assert "personal access token" in response.json()["errors"][0]["hint"]


def test_an_unknown_token_is_refused(client):
    response = rpc(client, bearer("hsq_pat_" + "x" * 43), "tools/list")

    assert (response.status_code, _codes(response)) == (401, ["invalid_token"])


def test_an_expired_token_is_refused_at_the_door(client, auth_headers, engine):
    """The spec's scenario."""
    token = bearer(make_token(client, auth_headers()))
    expire_tokens(engine)

    response = rpc(client, token, "initialize", {})

    assert (response.status_code, _codes(response)) == (401, ["token_expired"])


@pytest.mark.parametrize(("language", "marker"), [("cs", "Slovníček"), ("en", "Glossary")])
def test_the_instructions_are_in_the_accounts_language(client, auth_headers, language, marker):
    token = bearer(make_token(client, auth_headers(language=language)))

    assert marker in initialize(client, token)["instructions"]


# ---------------------------------------------------------------- tools are v1


def test_an_omitted_field_stays(client, auth_headers):
    """The spec's scenario: the tournament update naming only the city
    changes only the city (design D4)."""
    token = bearer(make_token(client, auth_headers()))
    call_tool(
        client,
        token,
        "create_draft",
        {"tournament": {"slug": "cup", "display_name": "Cup", "date": "2099-12-05"}},
    )
    call_tool(
        client, token, "update_tournament", {"slug": "cup", "changes": {"subtitle": "Spring"}}
    )
    before = call_tool(client, token, "get_setup", {"slug": "cup"})["answer"]

    after = call_tool(
        client, token, "update_tournament", {"slug": "cup", "changes": {"city": "Brno"}}
    )

    assert after["isError"] is False
    assert after["answer"]["city"] == "Brno"
    # what the setup lacks is derived from it, and a city was one of those things
    derived = {"city", "setup_missing"}
    assert {k: v for k, v in after["answer"].items() if k not in derived} == {
        k: v for k, v in before.items() if k not in derived
    }
    assert before["subtitle"] == after["answer"]["subtitle"] == "Spring"


def test_a_discipline_change_names_one_field(client, auth_headers):
    """The spec's scenario: a price changed through the tool is the v1
    operation's effect, the other fields kept."""
    token = bearer(make_token(client, auth_headers()))
    call_tool(
        client,
        token,
        "create_draft",
        {"tournament": {"slug": "cup", "display_name": "Cup", "date": "2099-12-05"}},
    )
    added = call_tool(
        client,
        token,
        "add_discipline",
        {"slug": "cup", "discipline": {"weapon": "LS", "capacity": 40, "fee": 800}},
    )["answer"]

    changed = call_tool(
        client,
        token,
        "update_discipline",
        {"slug": "cup", "discipline": added["slug"], "changes": {"fee": 600}},
    )["answer"]

    assert changed["fee"] == 600
    assert {k: v for k, v in changed.items() if k != "fee"} == {
        k: v for k, v in added.items() if k != "fee"
    }
    v1 = client.get("/api/v1/tournaments/cup", headers=token).json()
    assert [d["fee"] for d in v1["disciplines"]] == [600]


def test_a_read_only_token_gets_v1s_refusal(client, auth_headers):
    """The spec's scenario: setup at read adding a discipline is refused with
    `token_permission_missing` naming setup and write, with its hint."""
    organizer = auth_headers()
    writer = bearer(make_token(client, organizer, name="writer"))
    reader = bearer(make_token(client, organizer, setup="read", name="reader"))
    call_tool(
        client,
        writer,
        "create_draft",
        {"tournament": {"slug": "cup", "display_name": "Cup", "date": "2099-12-05"}},
    )

    refused = call_tool(
        client,
        reader,
        "add_discipline",
        {"slug": "cup", "discipline": {"weapon": "LS", "capacity": 40, "fee": 800}},
    )

    assert refused["isError"] is True
    (error,) = refused["answer"]["errors"]
    assert error["code"] == "token_permission_missing"
    assert error["params"] == {"area": "setup", "level": "write"}
    assert error["hint"]


def test_a_path_argument_stays_one_segment(client, auth_headers):
    """A discipline named `..` is not the tournament: deleting it is refused,
    and the tournament stands."""
    token = bearer(make_token(client, auth_headers()))
    call_tool(
        client,
        token,
        "create_draft",
        {"tournament": {"slug": "cup", "display_name": "Cup", "date": "2099-12-05"}},
    )

    refused = call_tool(client, token, "delete_discipline", {"slug": "cup", "discipline": ".."})

    assert refused["isError"] is True
    assert call_tool(client, token, "get_setup", {"slug": "cup"})["isError"] is False


# ---------------------------------------------------------------- reads and decisions


DECISIONS = {
    "decide_duplicate_group",
    "add_rule",
    "update_rule",
    "delete_rule",
    "issue_registrations",
    "delete_discipline",
    "delete_extra_item",
    "delete_discount_code",
}


def test_decisions_are_destructive_and_reads_read_only(client, auth_headers):
    """Every decision about people and every delete the spec names is marked
    destructive; every read is read-only; every tool states its permission
    first."""
    token = bearer(make_token(client, auth_headers()))
    tools = list_tools(client, token)

    destructive = {
        name for name, tool in tools.items() if tool["annotations"].get("destructiveHint")
    }
    assert destructive == DECISIONS
    for name, tool in tools.items():
        record = TOOLS[name]
        operation = next(op for op, rec in MCP_TOOLS.items() if rec == record)
        area, level = OPERATIONS[operation]
        assert tool["description"].startswith(f"[{area.value}: {level.value}] "), name
        read_only = tool["annotations"].get("readOnlyHint") is True
        assert read_only == (record.effect in (Effect.READ, Effect.FILE)), name


# ---------------------------------------------------------------- files


def test_file_tools_answer_an_address_and_no_token(client, auth_headers):
    """The spec's scenario: the roster tool answers an address and a curl
    reading `$HSQ_TOKEN`, and no answer carries the token."""
    secret = make_token(client, auth_headers(), data="write")
    token = bearer(secret)
    roster = {"discipline": "LS", "rows": [["1", "A", "", "", "", "", "ano"]]}

    answers = [
        call_tool(
            client, token, "export_roster", {"slug": "cup", "format": "pdf", "roster": roster}
        ),
        call_tool(client, token, "export_json", {"slug": "cup"}),
        call_tool(client, token, "upload_import", {"slug": "cup", "file": "entrants.xlsx"}),
    ]

    for answer in answers:
        assert answer["isError"] is False
        assert secret not in str(answer["raw"])
        assert set(answer["answer"]) == {"method", "url", "curl"}
        assert '-H "Authorization: Bearer $HSQ_TOKEN"' in answer["answer"]["curl"]
        assert answer["answer"]["url"] in answer["answer"]["curl"]
    pdf, export, upload = (answer["answer"] for answer in answers)
    assert pdf["url"].endswith("/api/v1/tournaments/cup/export/roster.pdf")
    assert "-o cup-LS.pdf" in pdf["curl"]
    assert "-o cup.json" in export["curl"]
    rentals = {"category": "rental", "rows": []}
    listed = call_tool(
        client, token, "export_roster", {"slug": "cup", "format": "png", "roster": rentals}
    )
    assert "-o cup-rental.png" in listed["answer"]["curl"]
    assert "-F file=@entrants.xlsx" in upload["curl"]


# ---------------------------------------------------------------- no personal data


def test_reading_the_fencer_list_logs_no_name(client, auth_headers, engine, caplog):
    """The spec's scenario: the log carries the tool, the token and the
    outcome, and nothing of the list."""
    seed = contract_seed.build(client, auth_headers, engine)
    token = bearer(make_token(client, seed.headers, setup="read", data="read"))

    with caplog.at_level(logging.DEBUG):
        read = call_tool(client, token, "list_fencers", {"slug": contract_seed.SLUG})

    assert read["isError"] is False
    names = {row["name"] for row in read["answer"]["rows"] if row.get("name")}
    assert names
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert "mcp tool=list_fencers" in logged
    for name in names:
        assert name not in logged
