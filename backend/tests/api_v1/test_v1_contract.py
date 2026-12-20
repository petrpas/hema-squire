"""The v1 contract holds still (spec public-api, v1 changes only compatibly;
Every v1 field and value is described; design add-public-api-v1 D6)."""

import copy

import pytest

from app import setup
from app.api_v1 import contract
from app.api_v1.enums import MissingItem
from app.main import app


@pytest.fixture(scope="module")
def document() -> contract.Document:
    return contract.render(contract.mounted_v1(app))


def test_the_document_is_the_committed_snapshot(document):
    """Every contract change shows as a diff of the snapshot. Regenerate it
    with `uv run python ../scripts/api_v1_snapshot.py`, which refuses a
    breaking change."""
    assert contract.dumps(document) == contract.SNAPSHOT.read_text(encoding="utf-8"), (
        "the v1 document differs from tests/api_v1/openapi.snapshot.json; "
        "run `uv run python ../scripts/api_v1_snapshot.py` from backend/"
    )


def test_every_field_and_value_is_described(document):
    assert contract.undescribed(document) == []


def test_an_undescribed_field_is_named(document):
    changed = copy.deepcopy(document)
    del changed["components"]["schemas"]["Tournament"]["properties"]["city"]["description"]
    changed["components"]["schemas"]["Mode"]["x-enum-descriptions"].pop("manual")
    assert contract.undescribed(changed) == ["Tournament.city", "Mode value 'manual'"]


def test_every_missing_item_setup_states_is_a_v1_value():
    """`setup_missing` is a v1 enum: an item Squire starts reporting must be
    given its v1 value and meaning, or reading a tournament would fail."""
    stated = {value for name, value in vars(setup).items() if name.startswith("MISSING_")}
    assert stated == {item.value for item in MissingItem}


# ---------------------------------------------------------------- breaking changes


def _schema(document, name):
    return document["components"]["schemas"][name]


def test_an_unchanged_document_breaks_nothing(document):
    assert contract.breaking_changes(document, copy.deepcopy(document)) == []


def test_a_removed_operation_breaks(document):
    new = copy.deepcopy(document)
    del new["paths"]["/tournaments/{slug}/features"]["patch"]
    assert contract.breaking_changes(document, new) == [
        "removed operation PATCH /tournaments/{slug}/features"
    ]


def test_a_removed_output_property_breaks(document):
    new = copy.deepcopy(document)
    del _schema(new, "Tournament")["properties"]["vs_prefix"]
    _schema(new, "Tournament")["required"].remove("vs_prefix")
    assert contract.breaking_changes(document, new) == ["removed property Tournament.vs_prefix"]


def test_a_newly_required_input_breaks(document):
    new = copy.deepcopy(document)
    _schema(new, "TournamentPatch").setdefault("required", []).append("city")
    assert contract.breaking_changes(document, new) == [
        "property TournamentPatch.city newly required on input"
    ]


def test_a_narrowed_input_type_breaks(document):
    new = copy.deepcopy(document)
    _schema(new, "TournamentPatch")["properties"]["vs_series"] = {
        "type": "integer",
        "description": "now never null",
    }
    assert contract.breaking_changes(document, new) == [
        "input type of TournamentPatch.vs_series narrowed"
    ]


def test_a_tightened_input_bound_breaks(document):
    new = copy.deepcopy(document)
    _schema(new, "TournamentCreate")["properties"]["display_name"]["maxLength"] = 10
    assert contract.breaking_changes(document, new) == [
        "input bound maxLength of TournamentCreate.display_name tightened"
    ]


def test_a_removed_input_enum_value_breaks(document):
    new = copy.deepcopy(document)
    _schema(new, "Mode")["enum"].remove("manual")
    assert contract.breaking_changes(document, new) == ["input enum Mode lost value 'manual'"]


def test_a_widened_output_type_breaks(document):
    new = copy.deepcopy(document)
    _schema(new, "Tournament")["properties"]["vs_prefix"] = {
        "anyOf": [{"type": "integer"}, {"type": "null"}],
        "description": "now nullable",
    }
    assert contract.breaking_changes(document, new) == [
        "output type of Tournament.vs_prefix widened"
    ]


def test_a_newly_required_parameter_breaks(document):
    new = copy.deepcopy(document)
    operation = new["paths"]["/tournaments/{slug}/rules"]["get"]
    phase = next(p for p in operation["parameters"] if p["name"] == "phase")
    phase["required"] = True
    assert contract.breaking_changes(document, new) == [
        "GET /tournaments/{slug}/rules: parameter phase newly required"
    ]


def test_an_added_optional_input_and_output_field_pass(document):
    """The additive change v1 is allowed: a new optional input field and a new
    output field, and a new output enum value."""
    new = copy.deepcopy(document)
    _schema(new, "TournamentPatch")["properties"]["venue_note"] = {
        "anyOf": [{"type": "string"}, {"type": "null"}],
        "description": "A new optional field.",
    }
    _schema(new, "Tournament")["properties"]["venue_note"] = {
        "type": "string",
        "description": "A new output field.",
    }
    _schema(new, "OperationStatus")["enum"].append("paused")
    assert contract.breaking_changes(document, new) == []


def test_an_added_operation_passes(document):
    new = copy.deepcopy(document)
    new["paths"]["/tournaments/{slug}/new-thing"] = copy.deepcopy(
        document["paths"]["/tournaments/{slug}/features"]
    )
    assert contract.breaking_changes(document, new) == []
