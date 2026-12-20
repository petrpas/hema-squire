"""Every console route is classified, and every v1 operation's permission is
the registry's (spec public-api, Every console route is classified; design
add-public-api-v1 D7)."""

from fastapi.routing import APIRoute, iter_route_contexts

from app.api_v1 import contract, registry
from app.main import app


def _console_routes() -> set[tuple[str, str]]:
    served: set[tuple[str, str]] = set()
    # FastAPI keeps an included router as one lazy entry of `app.routes`; the
    # contexts are the routes as served, each with its full path. The v1 mount
    # and the framework's own documentation routes are not APIRoutes
    for context in iter_route_contexts(app.routes):
        if not isinstance(context.route, APIRoute) or context.path is None:
            continue
        for method in context.methods or ():
            served.add((method, context.path))
    return served


def test_every_console_route_is_recorded():
    unrecorded = sorted(_console_routes() - set(registry.CONSOLE_ROUTES))
    assert unrecorded == [], f"record these in app/api_v1/registry.py: {unrecorded}"


def test_no_record_names_a_route_that_is_gone():
    stale = sorted(set(registry.CONSOLE_ROUTES) - _console_routes())
    assert stale == [], f"these records name no route: {stale}"


def test_an_offered_route_names_a_v1_operation():
    offered = {
        record.operation
        for record in registry.CONSOLE_ROUTES.values()
        if isinstance(record, registry.Offered)
    }
    assert offered <= set(registry.OPERATIONS)


def test_every_withheld_route_states_a_reason():
    for route, record in registry.CONSOLE_ROUTES.items():
        if isinstance(record, registry.Withheld):
            assert record.reason.strip(), route


def test_the_document_states_the_registry_permission_of_every_operation():
    """The permission a route enforces is read from the registry, and the
    document states the same one, so neither can drift from the other."""
    document = contract.render(contract.mounted_v1(app))
    stated = {}
    for item in document["paths"].values():
        for operation in item.values():
            permission = operation["x-token-permission"]
            stated[operation["operationId"]] = (permission["area"], permission["level"])
            assert (
                f"**{permission['area']}** at **{permission['level']}**"
                in (operation["description"])
            )
    expected = {
        name: (area.value, level.value) for name, (area, level) in registry.OPERATIONS.items()
    }
    assert stated == expected
