"""v1's setup operations: adapters over the console's tournament, discipline,
extra item, discount code and taxonomy routes (design add-public-api-v1 D2,
D8).

Each adapter authorizes through its dependency, calls the console route, and
reads the answer into v1's models. A write that changes the tournament answers
the tournament as the console's detail then reads it, `setup_missing`
included, so a normalised value is what the client sees (spec public-api, A v1
operation does what the console does).

A PATCH sends only what the client set (`exclude_unset`). Where the console
route replaces a whole object (features, a discipline, an extra item), the
adapter first reads the object and lays the client's fields over it, so an
omitted field keeps its value here too.
"""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Response
from pydantic import BaseModel

from app.api_v1.caller import Caller, Slug, account_caller, tournament_caller
from app.api_v1.errors import V1Error, entry
from app.api_v1.models_setup import (
    Discipline,
    DisciplineIn,
    DisciplinePatch,
    DiscountCode,
    DiscountCodeIn,
    ExclusionsIn,
    ExtraItem,
    ExtraItemIn,
    ExtraItemPatch,
    Features,
    FeaturesPatch,
    ModeIn,
    TournamentCreate,
)
from app.api_v1.models_tournament import (
    SetupSuggestions,
    Tournament,
    TournamentPatch,
    mode_to_console,
    tournament_from_console,
)
from app.api_v1.routing import operation

router = APIRouter(tags=["setup"])

DisciplineSlug = Annotated[str, Path(description="The discipline's slug within the tournament.")]
ItemId = Annotated[int, Path(description="The extra item's identifier.", ge=1)]
CodeId = Annotated[int, Path(description="The discount code's identifier.", ge=1)]


def _caller(name: str) -> Any:
    return Depends(tournament_caller(name))


def _body(model: BaseModel) -> dict[str, Any]:
    return model.model_dump(mode="json", exclude_unset=True)


async def _tournament(caller: Caller, slug: str) -> Tournament:
    response = await caller.send("GET", f"/tournaments/{slug}")
    return tournament_from_console(response.json())


# ---------------------------------------------------------------- tournaments


@router.get(
    "/tournaments",
    **operation(
        "list_tournaments",
        "List the account's tournaments",
        "Every tournament the account can open in the console, drafts included, cancelled "
        "ones left out, by date. `setup_missing` is null here; read one tournament for it.",
    ),
)
async def list_tournaments(
    caller: Annotated[Caller, Depends(account_caller("list_tournaments"))],
) -> list[Tournament]:
    response = await caller.send("GET", "/tournaments")
    return [tournament_from_console(item) for item in response.json()]


@router.post(
    "/tournaments",
    status_code=201,
    **operation(
        "create_tournament",
        "Create a draft tournament",
        "A new draft owned by the account, in its language. It reaches nobody until it is "
        "published, which is done in the browser. The token needs setup at write over every "
        "tournament. Answers the new tournament with `setup_missing` null; read it for that. "
        "An owner who has not accepted the organizer data terms is refused every later step "
        "until they do, in the browser.",
    ),
)
async def create_tournament(
    data: TournamentCreate,
    caller: Annotated[Caller, Depends(account_caller("create_tournament"))],
) -> Tournament:
    # answered from the creation itself, as the console answers it, and not
    # read back: reading needs console access, which an account that has
    # just become an owner without the organizer terms does not yet have, so
    # a read-back would refuse a creation that happened
    response = await caller.send("POST", "/tournaments", json=_body(data))
    return tournament_from_console(response.json())


@router.get(
    "/tournaments/{slug}",
    **operation(
        "read_tournament",
        "Read a tournament's setup",
        "Its setup, with `setup_missing` listing what it lacks for publication.",
    ),
)
async def read_tournament(
    slug: Slug, caller: Annotated[Caller, _caller("read_tournament")]
) -> Tournament:
    return await _tournament(caller, slug)


@router.patch(
    "/tournaments/{slug}",
    **operation(
        "update_tournament",
        "Change a tournament's setup",
        "Sets the fields given and leaves the rest. Answers the setup as stored.",
    ),
)
async def update_tournament(
    slug: Slug, data: TournamentPatch, caller: Annotated[Caller, _caller("update_tournament")]
) -> Tournament:
    await caller.send("PATCH", f"/tournaments/{slug}", json=_body(data))
    return await _tournament(caller, slug)


@router.get(
    "/tournaments/{slug}/features",
    **operation("read_features", "Read a tournament's switches"),
)
async def read_features(
    slug: Slug, caller: Annotated[Caller, _caller("read_features")]
) -> Features:
    return await caller.read(Features, "GET", f"/tournaments/{slug}/features")


@router.patch(
    "/tournaments/{slug}/features",
    **operation(
        "update_features",
        "Change a tournament's switches",
        "Sets the switches given and leaves the rest. Answers the tournament.",
    ),
)
async def update_features(
    slug: Slug, data: FeaturesPatch, caller: Annotated[Caller, _caller("update_features")]
) -> Tournament:
    current = await caller.read(Features, "GET", f"/tournaments/{slug}/features")
    merged = {**current.model_dump(), **_body(data)}
    await caller.send("PATCH", f"/tournaments/{slug}/features", json=merged)
    return await _tournament(caller, slug)


@router.patch(
    "/tournaments/{slug}/mode",
    **operation(
        "set_mode",
        "Set a tournament's mode",
        "Automatic or manual. Fixed once the tournament is published. Answers the tournament.",
    ),
)
async def set_mode(
    slug: Slug, data: ModeIn, caller: Annotated[Caller, _caller("set_mode")]
) -> Tournament:
    body = {"registrations_kept_by": mode_to_console(data.mode)}
    await caller.send("PATCH", f"/tournaments/{slug}/registrations-kept-by", json=body)
    return await _tournament(caller, slug)


@router.put(
    "/tournaments/{slug}/discipline-exclusions",
    **operation(
        "set_discipline_exclusions",
        "Set which disciplines exclude each other",
        "Replaces the whole set of exclusive pairs. Answers the tournament.",
    ),
)
async def set_discipline_exclusions(
    slug: Slug, data: ExclusionsIn, caller: Annotated[Caller, _caller("set_discipline_exclusions")]
) -> Tournament:
    await caller.send("PUT", f"/tournaments/{slug}/discipline-exclusions", json=_body(data))
    return await _tournament(caller, slug)


# ---------------------------------------------------------------- disciplines


@router.post(
    "/tournaments/{slug}/disciplines",
    status_code=201,
    **operation("add_discipline", "Add a discipline"),
)
async def add_discipline(
    slug: Slug, data: DisciplineIn, caller: Annotated[Caller, _caller("add_discipline")]
) -> Discipline:
    return await caller.read(
        Discipline, "POST", f"/tournaments/{slug}/disciplines", json=_body(data)
    )


def _find(items: list[dict[str, Any]], key: str, value: object, code: str) -> dict[str, Any]:
    found = next((item for item in items if item.get(key) == value), None)
    if found is None:
        raise V1Error(404, [entry(code, status=404)])
    return found


# what a discipline's update keeps when the client omits it; the slug, the
# order and the conditions are kept by the console itself when not sent
_DISCIPLINE_KEPT = (
    "name",
    "weapon",
    "gender",
    "material",
    "kind",
    "team_min",
    "team_max",
    "capacity",
    "fee",
    "fee_early",
    "fee_eur",
    "fee_early_eur",
    "schedule_when",
    "schedule_where",
    "ruleset",
)


@router.patch(
    "/tournaments/{slug}/disciplines/{discipline}",
    **operation(
        "update_discipline",
        "Change a discipline",
        "Sets the fields given and leaves the rest.",
    ),
)
async def update_discipline(
    slug: Slug,
    discipline: DisciplineSlug,
    data: DisciplinePatch,
    caller: Annotated[Caller, _caller("update_discipline")],
) -> Discipline:
    detail = (await caller.send("GET", f"/tournaments/{slug}")).json()
    current = _find(detail["disciplines"], "slug", discipline, "discipline_not_found")
    body = {key: current[key] for key in _DISCIPLINE_KEPT} | _body(data)
    return await caller.read(
        Discipline, "PATCH", f"/tournaments/{slug}/disciplines/{discipline}", json=body
    )


@router.delete(
    "/tournaments/{slug}/disciplines/{discipline}",
    status_code=204,
    **operation(
        "delete_discipline",
        "Delete a discipline",
        "Refused while registrations reference it.",
    ),
)
async def delete_discipline(
    slug: Slug, discipline: DisciplineSlug, caller: Annotated[Caller, _caller("delete_discipline")]
) -> Response:
    await caller.send("DELETE", f"/tournaments/{slug}/disciplines/{discipline}")
    return Response(status_code=204)


# ---------------------------------------------------------------- extra items


@router.post(
    "/tournaments/{slug}/extra-items",
    status_code=201,
    **operation("add_extra_item", "Add an extra item"),
)
async def add_extra_item(
    slug: Slug, data: ExtraItemIn, caller: Annotated[Caller, _caller("add_extra_item")]
) -> ExtraItem:
    return await caller.read(
        ExtraItem, "POST", f"/tournaments/{slug}/extra-items", json=_body(data)
    )


_ITEM_KEPT = tuple(name for name in ExtraItemIn.model_fields)


@router.patch(
    "/tournaments/{slug}/extra-items/{item_id}",
    **operation(
        "update_extra_item", "Change an extra item", "Sets the fields given and leaves the rest."
    ),
)
async def update_extra_item(
    slug: Slug,
    item_id: ItemId,
    data: ExtraItemPatch,
    caller: Annotated[Caller, _caller("update_extra_item")],
) -> ExtraItem:
    detail = (await caller.send("GET", f"/tournaments/{slug}")).json()
    current = _find(detail["extra_items"], "id", item_id, "extra_item_not_found")
    body = {key: current[key] for key in _ITEM_KEPT} | _body(data)
    return await caller.read(
        ExtraItem, "PATCH", f"/tournaments/{slug}/extra-items/{item_id}", json=body
    )


@router.delete(
    "/tournaments/{slug}/extra-items/{item_id}",
    status_code=204,
    **operation("delete_extra_item", "Delete an extra item"),
)
async def delete_extra_item(
    slug: Slug, item_id: ItemId, caller: Annotated[Caller, _caller("delete_extra_item")]
) -> Response:
    await caller.send("DELETE", f"/tournaments/{slug}/extra-items/{item_id}")
    return Response(status_code=204)


# ---------------------------------------------------------------- discount codes


@router.get(
    "/tournaments/{slug}/discount-codes",
    **operation("list_discount_codes", "List the discount codes"),
)
async def list_discount_codes(
    slug: Slug, caller: Annotated[Caller, _caller("list_discount_codes")]
) -> list[DiscountCode]:
    return await caller.read(list[DiscountCode], "GET", f"/tournaments/{slug}/discount-codes")


@router.post(
    "/tournaments/{slug}/discount-codes",
    status_code=201,
    **operation("create_discount_code", "Create a discount code"),
)
async def create_discount_code(
    slug: Slug, data: DiscountCodeIn, caller: Annotated[Caller, _caller("create_discount_code")]
) -> DiscountCode:
    return await caller.read(
        DiscountCode, "POST", f"/tournaments/{slug}/discount-codes", json=_body(data)
    )


@router.put(
    "/tournaments/{slug}/discount-codes/{code_id}",
    **operation(
        "update_discount_code",
        "Replace a discount code",
        "Replaces the whole code. Once a registration carries it, only its name and limit "
        "may change.",
    ),
)
async def update_discount_code(
    slug: Slug,
    code_id: CodeId,
    data: DiscountCodeIn,
    caller: Annotated[Caller, _caller("update_discount_code")],
) -> DiscountCode:
    return await caller.read(
        DiscountCode,
        "PUT",
        f"/tournaments/{slug}/discount-codes/{code_id}",
        json=data.model_dump(mode="json"),
    )


@router.delete(
    "/tournaments/{slug}/discount-codes/{code_id}",
    status_code=204,
    **operation("delete_discount_code", "Delete a discount code"),
)
async def delete_discount_code(
    slug: Slug, code_id: CodeId, caller: Annotated[Caller, _caller("delete_discount_code")]
) -> Response:
    await caller.send("DELETE", f"/tournaments/{slug}/discount-codes/{code_id}")
    return Response(status_code=204)


# ---------------------------------------------------------------- the account's


@router.get(
    "/taxonomy/disciplines",
    **operation(
        "read_discipline_taxonomy",
        "Read the discipline taxonomy",
        "The known disciplines as a map from taxonomy code to name. A discipline's weapon, "
        "gender and material select its code.",
    ),
)
async def read_discipline_taxonomy(
    caller: Annotated[Caller, Depends(account_caller("read_discipline_taxonomy"))],
) -> dict[str, str]:
    return await caller.read(dict[str, str], "GET", "/taxonomy/disciplines")


@router.get(
    "/suggestions",
    **operation(
        "read_setup_suggestions",
        "Read the account's setup suggestions",
        "Values the account used on its earlier tournaments.",
    ),
)
async def read_setup_suggestions(
    caller: Annotated[Caller, Depends(account_caller("read_setup_suggestions"))],
) -> SetupSuggestions:
    return await caller.read(SetupSuggestions, "GET", "/tournaments/suggestions")
