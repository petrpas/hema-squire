"""Every refusal code reachable through a v1 operation has a hint (spec
public-api, Every v1 refusal carries a stable code and a hint; design
add-public-api-v1 D4).

"Reachable" is read off the source: the console routers v1 fronts, the modules
their routes call that refuse, the field types and models that validate, and
v1's own refusals. Codes are collected from `HTTPException(detail=...)`,
`{"code": ...}` details, `FieldValueError` and the `ValueError(code)` of a
validator, plus the closed codes of `app.errors._TYPE_CODE_MAP`. A module
added to that path belongs in `SOURCES`.
"""

import re
from pathlib import Path

from app import errors
from app.api_v1 import errors as v1_errors
from app.api_v1.hints import HINTS

APP = Path(__file__).resolve().parents[2] / "app"

SOURCES = (
    "routers/tournaments.py",
    "routers/import_api.py",
    "routers/rules_api.py",
    "routers/export_api.py",
    "routers/discount_codes_api.py",
    "routers/taxonomy_api.py",
    "auth.py",
    "setup.py",
    "rules.py",
    "substitution.py",
    "amendment.py",
    "exclusivity.py",
    "discount_codes.py",
    "money_bounds.py",
    "fieldtypes.py",
    "schemas.py",
    "dedup.py",
    "importer.py",
    "issuing.py",
    "operations.py",
    "qualification.py",
    "sheet.py",
    "exporttables.py",
    "rosterprint.py",
    "roster.py",
    "api_v1/caller.py",
    "api_v1/routes_setup.py",
    "api_v1/routes_data.py",
    "api_v1/routes_import.py",
)

PATTERNS = (
    r'detail=f?"([a-z][a-z_]+)',
    r'"code": "([a-z][a-z_]+)"',
    r'FieldValueError\(\s*[^,]+,\s*"([a-z][a-z_]+)"',
    r'ValueError\("([a-z][a-z_]+)"\)',
    r'entry\(\s*"([a-z][a-z_]+)"',
)

# what the patterns also catch and is no code: a dict key read back, a
# docstring's illustration
NOT_CODES = frozenset({"code", "reason", "snake_case"})


def _reachable_codes() -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for source in SOURCES:
        text = (APP / source).read_text(encoding="utf-8")
        for pattern in PATTERNS:
            for match in re.finditer(pattern, text):
                found.setdefault(match.group(1), set()).add(source)
    for code in errors._TYPE_CODE_MAP.values():  # noqa: SLF001 -- the closed set itself
        found.setdefault(code, set()).add("errors._TYPE_CODE_MAP")
    return {code: where for code, where in found.items() if code not in NOT_CODES}


def _v1_name(code: str) -> str:
    """The code as v1 answers it, after its renames. A code an f-string
    finishes (`..._for_year_{year}`) is caught up to its value; one is supplied."""
    return v1_errors.entry(f"{code}0" if code.endswith("_") else code).code


def test_every_reachable_code_has_a_hint():
    unhinted = sorted(
        f"{code} ({', '.join(sorted(where))})"
        for code, where in _reachable_codes().items()
        if _v1_name(code) not in HINTS
    )
    assert unhinted == [], "add these to app/api_v1/hints.py"


def test_every_hint_is_one_line():
    for code, hint in HINTS.items():
        assert hint.strip() and "\n" not in hint, code
        assert re.fullmatch(r"[a-z][a-z0-9_]*", code), code


def test_a_code_carrying_its_value_is_renamed():
    error = v1_errors.entry("vs_series_exhausted_for_year_2031")
    assert (error.code, error.params) == ("vs_series_exhausted", {"year": 2031})


def test_a_framework_error_type_becomes_bad_type():
    error = v1_errors.entry("bool_parsing", status=422)
    assert (error.code, error.params) == ("bad_type", {"type": "bool_parsing"})


def test_a_sentence_from_a_validator_becomes_invalid():
    error = v1_errors.entry("team_max must not be below team_min", status=422)
    assert error.code == "invalid"
    assert error.params == {"message": "team_max must not be below team_min"}
