"""Contract fuzzing over the OpenAPI schema FastAPI publishes (phase 4 of
`openspec/changes/static-analysis-spec.md`).

One file, every operation. Schemathesis reads the schema and generates the
inputs from it, so this asks something the hand-written suite does not: for
anything the schema says is a valid request, does the app answer without
falling over, and does what it answers match what the schema promised.
"""

import hypothesis
import pytest
import schemathesis
from schemathesis.checks import not_a_server_error
from schemathesis.specs.openapi.checks import response_schema_conformance

from app.dedup import DedupLLM, MergeProposal, ThreeBands, default_merge, get_dedup_llm
from app.hr_index import HRProfile
from app.hr_match import HRMatcher, HRMatchResult, get_hr_matcher
from app.hr_sync import HRFetcher, get_hr_fetcher
from app.main import app
from tests import contract_seed
from tests.test_hr_integration import FIGHTERS, IndexFetcher, fighters_html

# an automatic tournament's imported and hand-entered rows, made before
# `manual-entry-registers`: the state these tests exercise is left as it is
pytestmark = pytest.mark.usefixtures("before_manual_entry_registers")

# Exactly the two questions this phase set out to ask (static-analysis spec,
# phase 4): does a schema-valid request ever produce a 500, and does what comes
# back match what the schema promised. Schemathesis v4 offers a dozen more, and
# the rest were tried and turned off deliberately:
#
#   status_code_conformance   FastAPI documents 200 and 422 and nothing else,
#                             so every 401/403/404/409 this application returns
#                             on purpose reads as undocumented. 188 findings,
#                             all of them the framework's default docs.
#   missing_required_header   Reports 404 where it wanted 401, because a route's
#                             tournament lookup resolves before its auth
#                             dependency. Real, and a deliberate non-secret: a
#                             slug is public in `/api/tournaments/open`, so the
#                             404 discloses nothing the listing does not.
#   unsupported_method,       Starlette answers 404 rather than 405 for an
#   allow_header_conformance  undeclared method, and its `Allow` header is its
#                             own. Framework behaviour, not this application's.
#   positive_data_acceptance  Generates strings for `format: email` that
#                             `email-validator` rejects. The rejection is right.
#   negative_data_rejection   Counts pydantic's documented coercion as a schema
#                             violation.
CONTRACT_CHECKS = [not_a_server_error, response_schema_conformance]

schema = schemathesis.openapi.from_asgi("/openapi.json", app)
# Off: schemathesis 4.26 harvests literals from every module the app imports
# and substitutes them into generated values. A float landing on a decimal
# field's string pattern crashes inside Hypothesis (`'float' object has no
# attribute 'endswith'`, reported as FlakyStrategyDefinition) — the tool's own
# error, not the app's. Which operation trips it moves with any new module: a
# migration that does nothing was enough to make PATCH /api/tournaments/{slug}
# fail. Generation from the schema alone asks the same two questions.
schema.config.analysis.constants.enabled = False

# The public v1 API is a document of its own (spec public-api), and the same
# two questions are asked of it: its routes call the console's in-process, so
# a 500 behind an adapter, or an answer the curated v1 models do not describe,
# shows here. Its paths are relative to the document's server, `/api/v1`.
v1_schema = schemathesis.openapi.from_asgi("/api/v1/openapi.json", app)
v1_schema.config.analysis.constants.enabled = False


class SilentMatcher:
    """Finds nobody: the match operation runs its whole path without a model."""

    def match(self, fencers: list[dict], candidates: list[HRProfile]) -> list[HRMatchResult]:
        return [
            HRMatchResult(
                name=fencer.get("name") or "",
                club=fencer.get("club"),
                hr_id=None,
                matched_name=None,
                matched_club=None,
                nationality=fencer.get("nationality"),
            )
            for fencer in fencers
        ]


class SilentDedup:
    """Calls nothing a duplicate, so the dedup operation runs without a model."""

    def propose_merge(self, records: list[dict], language: str) -> MergeProposal:
        return MergeProposal(fields=default_merge(records), note="")

    def classify(self, records: list[dict]) -> ThreeBands:
        return ThreeBands()


@pytest.fixture
def seeded(client, auth_headers, engine, monkeypatch):
    """One tournament with something of everything, built once per operation.

    A fixture rather than a call in the test body: the body runs once per
    generated input, so a second signup would answer 409 and a second tournament
    409 again. The scope this belongs to is the test function, which is also the
    scope of the database it writes to."""
    # the suite runs with no model configured, where match and dedup answer a
    # deliberate 503 that `not_a_server_error` cannot tell from a crash; a
    # model that finds nothing lets both run their whole path instead
    matcher: HRMatcher = SilentMatcher()
    deduper: DedupLLM = SilentDedup()
    app.dependency_overrides[get_hr_matcher] = lambda: matcher
    app.dependency_overrides[get_dedup_llm] = lambda: deduper
    # nor does it reach hemaratings.com: offline, the refresh answers its
    # deliberate 502, which reads as a crash for the same reason. A listing
    # the plausibility floor accepts lets the refresh run its whole path.
    fetcher: HRFetcher = IndexFetcher(fighters_html(FIGHTERS))
    app.dependency_overrides[get_hr_fetcher] = lambda: fetcher
    monkeypatch.setattr("app.hr_sync.MIN_PLAUSIBLE_FIGHTERS", 2)
    return contract_seed.build(client, auth_headers, engine)


@schema.parametrize()
@hypothesis.settings(
    # The database is built by the `client` fixture, which is function-scoped,
    # so it is not rebuilt between the inputs Hypothesis generates for one
    # operation — state accumulates across them. That is deliberate here rather
    # than merely tolerated: the question this file asks is whether an
    # operation can be made to fall over, and a request arriving against a
    # database earlier requests have already written to is the ordinary case,
    # not a contrived one. Isolation that matters is per-operation, and each
    # generated test gets its own fixture and its own empty database.
    suppress_health_check=[hypothesis.HealthCheck.function_scoped_fixture],
)
def test_api_contract(case, seeded):
    """Every operation, authenticated, against a tournament that exists.

    Both halves are deliberate. Unauthenticated, every guarded route answers 401
    from the dependency and no handler is reached. Unseeded, a generated `slug`
    answers 404 for the same reason — three quarters of all requests did, and
    only 15 of 108 operations ever reached a 2xx. Substituting the real ids
    leaves the bodies and queries fuzzed, which is where a generated value can
    find something a random id never will.
    """
    # The trade this makes: a path id is no longer fuzzed, so an id the route
    # cannot handle — 2**63 overflows SQLite's INTEGER, which is a 500 the body
    # fields were bounded against — is not reached through a path parameter.
    # Worth it: unsubstituted, three quarters of every request answered 404 and
    # the handlers behind them were never run at all.
    for name, value in seeded.path_params.items():
        if case.path_parameters and name in case.path_parameters:
            case.path_parameters[name] = value
    case.call_and_validate(headers=seeded.headers, checks=CONTRACT_CHECKS)


@v1_schema.parametrize()
@hypothesis.settings(suppress_health_check=[hypothesis.HealthCheck.function_scoped_fixture])
def test_api_v1_contract(case, seeded):
    """Every v1 operation, as the seeded organizer, against the seeded
    tournament — the same reasoning and the same substitution as the console's
    above. A session is a credential v1 accepts, so no token is minted."""
    for name, value in seeded.path_params.items():
        if case.path_parameters and name in case.path_parameters:
            case.path_parameters[name] = value
    case.call_and_validate(headers=seeded.headers, checks=CONTRACT_CHECKS)
