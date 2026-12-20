"""The address parts of v1 operations as tool arguments: the same names,
descriptions and bounds v1 declares for its path and query parameters, read
from v1's own declarations so the two cannot drift (design add-organizer-mcp
D4)."""

from typing import Annotated, Any, get_args

from pydantic import Field

from app.api_v1.caller import Slug
from app.api_v1.routes_data import RuleId
from app.api_v1.routes_import import OperationId
from app.api_v1.routes_setup import CodeId, DisciplineSlug, ItemId


def _description(alias: Any) -> str:
    """The description v1 gave the parameter."""
    for info in get_args(alias)[1:]:
        text = getattr(info, "description", None)
        if isinstance(text, str):
            return text
    raise ValueError(f"{alias} carries no description")


TournamentSlug = Annotated[str, Field(min_length=1, description=_description(Slug))]
DisciplineKey = Annotated[str, Field(min_length=1, description=_description(DisciplineSlug))]
ItemKey = Annotated[int, Field(ge=1, description=_description(ItemId))]
CodeKey = Annotated[int, Field(ge=1, description=_description(CodeId))]
RuleKey = Annotated[int, Field(ge=1, description=_description(RuleId))]
OperationKey = Annotated[int, Field(ge=1, description=_description(OperationId))]
