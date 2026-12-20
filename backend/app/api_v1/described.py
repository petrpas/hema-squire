"""Enums whose every value carries its meaning (spec public-api, Every v1 field
and value is described).

JSON Schema has no place for a description per enum value, so each v1 enum
publishes its values' meanings beside `enum` under `x-enum-descriptions`, a
map from value to sentence. The description check reads that map, and so does
an agent.

A value is declared with its sentence:

    class Area(DescribedEnum):
        SETUP = "setup", "The tournament's own settings."

Every enum a v1 model uses is one of these, never a `Literal` or a console
enum: a console enum gaining a value would widen a v1 input without anyone
deciding it, and a `Literal` has nowhere to put the sentences.
"""

import enum
from typing import Any, Self

from pydantic import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema


class DescribedEnum(enum.StrEnum):
    description: str

    def __new__(cls, value: str, description: str) -> Self:
        member = str.__new__(cls, value)
        member._value_ = value
        member.description = description
        return member

    @classmethod
    def __get_pydantic_json_schema__(
        cls, core_schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        schema = handler(core_schema)
        target = handler.resolve_ref_schema(schema)
        target["x-enum-descriptions"] = {member.value: member.description for member in cls}
        return schema


def described_values(schema: dict[str, Any]) -> dict[str, str]:
    """The value sentences a rendered enum schema carries, or none."""
    found = schema.get("x-enum-descriptions")
    return found if isinstance(found, dict) else {}
