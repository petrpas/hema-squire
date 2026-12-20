"""The v1 contract as a document, and the two checks made of it (design
add-public-api-v1 D6; spec public-api, v1 changes only compatibly, Every v1
field and value is described).

`backend/tests/api_v1/openapi.snapshot.json` is the contract. A test fails on
any difference between it and the document rendered here, so every change to
the contract is a diff of that file in review. The file is rewritten only by
`scripts/api_v1_snapshot.py`, which first asks `breaking_changes` and refuses
to write on any.

A small checker over two JSON documents rather than a tool such as `oasdiff`:
one fewer toolchain, and the rule set is short. It is deliberately strict where
it is unsure, since a false break costs a look and a missed one costs a client.
"""

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from fastapi import FastAPI

from app.api_v1.described import described_values

SNAPSHOT = Path(__file__).resolve().parents[2] / "tests" / "api_v1" / "openapi.snapshot.json"

Document = dict[str, Any]
_METHODS = ("get", "put", "post", "delete", "patch", "head", "options")
_REF = "#/components/schemas/"


def mounted_v1(root: FastAPI) -> FastAPI:
    """The v1 application mounted in `root`."""
    for route in root.routes:
        if getattr(route, "path", None) == "/api/v1":
            mounted = getattr(route, "app", None)
            if isinstance(mounted, FastAPI):
                return mounted
    raise LookupError("no v1 application is mounted at /api/v1")


def render(v1: FastAPI) -> Document:
    """The v1 document, as JSON reads it back: what the snapshot holds."""
    return json.loads(json.dumps(v1.openapi()))


def dumps(document: Document) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def load_snapshot(path: Path = SNAPSHOT) -> Document:
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- descriptions


def _walk(node: Any, where: str) -> Iterator[tuple[str, dict[str, Any]]]:
    if isinstance(node, dict):
        yield where, node
        for key, value in node.items():
            yield from _walk(value, f"{where}/{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _walk(value, f"{where}/{index}")


def undescribed(document: Document) -> list[str]:
    """Every field, parameter and enum value of the document without a
    description, each named by where it is."""
    found: list[str] = []
    for name, schema in document.get("components", {}).get("schemas", {}).items():
        for field, prop in schema.get("properties", {}).items():
            if not str(prop.get("description", "")).strip():
                found.append(f"{name}.{field}")
    for path, item in document.get("paths", {}).items():
        for method in _METHODS:
            operation = item.get(method)
            if operation is None:
                continue
            for parameter in operation.get("parameters", []):
                if not str(parameter.get("description", "")).strip():
                    found.append(f"{method.upper()} {path} parameter {parameter.get('name')}")
    for where, node in _walk(document, ""):
        values = node.get("enum")
        if not isinstance(values, list):
            continue
        described = described_values(node)
        for value in values:
            if not str(described.get(str(value), "")).strip():
                found.append(f"{node.get('title', where)} value {value!r}")
    return found


# ---------------------------------------------------------------- compatibility


def _refs(node: Any) -> set[str]:
    return {
        node_ref.removeprefix(_REF)
        for _, child in _walk(node, "")
        if isinstance(node_ref := child.get("$ref"), str)
    }


def _closure(document: Document, roots: set[str]) -> set[str]:
    schemas = document.get("components", {}).get("schemas", {})
    seen: set[str] = set()
    pending = list(roots)
    while pending:
        name = pending.pop()
        if name in seen or name not in schemas:
            continue
        seen.add(name)
        pending.extend(_refs(schemas[name]) - seen)
    return seen


def _operations(document: Document) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        (method.upper(), path): item[method]
        for path, item in document.get("paths", {}).items()
        for method in _METHODS
        if method in item
    }


def _directions(document: Document) -> tuple[set[str], set[str]]:
    """The component schemas a client sends (inputs) and receives (outputs)."""
    inputs: set[str] = set()
    outputs: set[str] = set()
    for operation in _operations(document).values():
        inputs |= _refs(operation.get("requestBody", {})) | _refs(operation.get("parameters", []))
        outputs |= _refs(operation.get("responses", {}))
    return _closure(document, inputs), _closure(document, outputs)


def _types(node: dict[str, Any]) -> frozenset[str]:
    """What a schema node admits, as a set of type names comparable across
    versions: `ref:Name`, `array[...]`, or a JSON type."""
    if "$ref" in node:
        return frozenset({"ref:" + str(node["$ref"]).removeprefix(_REF)})
    for combinator in ("anyOf", "oneOf", "allOf"):
        if combinator in node:
            return frozenset().union(*(_types(branch) for branch in node[combinator]))
    kind = node.get("type")
    if kind == "array":
        items = node.get("items", {})
        return frozenset(f"array[{t}]" for t in _types(items)) or frozenset({"array[*]"})
    if isinstance(kind, list):
        return frozenset(str(k) for k in kind)
    if kind is None:
        return frozenset({"*"})
    return frozenset({str(kind)})


_TIGHTER_WHEN_LOWER = ("maxLength", "maximum", "exclusiveMaximum", "maxItems")
_TIGHTER_WHEN_HIGHER = ("minLength", "minimum", "exclusiveMinimum", "minItems")


def _tightened(old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    """Bounds an input field newly holds a client to."""
    changes = []
    for key in _TIGHTER_WHEN_LOWER:
        if key in new and (key not in old or new[key] < old[key]):
            changes.append(key)
    for key in _TIGHTER_WHEN_HIGHER:
        if key in new and (key not in old or new[key] > old[key]):
            changes.append(key)
    if "pattern" in new and new.get("pattern") != old.get("pattern"):
        changes.append("pattern")
    return changes


def _schema_breaks(
    name: str, old: dict[str, Any], new: dict[str, Any], is_input: bool, is_output: bool
) -> list[str]:
    breaks: list[str] = []
    old_props = old.get("properties", {})
    new_props = new.get("properties", {})
    for field in old_props:
        if field not in new_props:
            breaks.append(f"removed property {name}.{field}")
    if is_input:
        newly_required = set(new.get("required", [])) - set(old.get("required", []))
        for field in sorted(newly_required):
            breaks.append(f"property {name}.{field} newly required on input")
        removed_values = set(old.get("enum", [])) - set(new.get("enum", []))
        for value in sorted(removed_values, key=str):
            breaks.append(f"input enum {name} lost value {value!r}")
    for field, old_prop in old_props.items():
        new_prop = new_props.get(field)
        if new_prop is None:
            continue
        old_types, new_types = _types(old_prop), _types(new_prop)
        if is_input and not new_types >= old_types:
            breaks.append(f"input type of {name}.{field} narrowed")
        if is_output and not new_types <= old_types:
            breaks.append(f"output type of {name}.{field} widened")
        if is_input:
            for bound in _tightened(old_prop, new_prop):
                breaks.append(f"input bound {bound} of {name}.{field} tightened")
    return breaks


def _operation_breaks(key: tuple[str, str], old: dict[str, Any], new: dict[str, Any]) -> list[str]:
    where = f"{key[0]} {key[1]}"
    breaks: list[str] = []
    old_params = {(p["in"], p["name"]): p for p in old.get("parameters", [])}
    new_params = {(p["in"], p["name"]): p for p in new.get("parameters", [])}
    for place, name in old_params:
        if (place, name) not in new_params:
            breaks.append(f"{where}: removed parameter {name}")
    for (place, name), param in new_params.items():
        before = old_params.get((place, name))
        if param.get("required") and (before is None or not before.get("required")):
            breaks.append(f"{where}: parameter {name} newly required")
        if before is not None:
            if not _types(param.get("schema", {})) >= _types(before.get("schema", {})):
                breaks.append(f"{where}: type of parameter {name} narrowed")
            for bound in _tightened(before.get("schema", {}), param.get("schema", {})):
                breaks.append(f"{where}: bound {bound} of parameter {name} tightened")
    old_body, new_body = old.get("requestBody"), new.get("requestBody")
    if new_body is not None and new_body.get("required"):
        if old_body is None or not old_body.get("required"):
            breaks.append(f"{where}: request body newly required")
    if old_body is not None and new_body is not None:
        removed = set(old_body.get("content", {})) - set(new_body.get("content", {}))
        for media in sorted(removed):
            breaks.append(f"{where}: request body no longer accepts {media}")
    return breaks


def breaking_changes(old: Document, new: Document) -> list[str]:
    """What a client written against `old` would notice in `new`. Empty means
    `new` may replace `old` as v1."""
    breaks: list[str] = []
    old_ops, new_ops = _operations(old), _operations(new)
    for key, operation in old_ops.items():
        if key not in new_ops:
            breaks.append(f"removed operation {key[0]} {key[1]}")
            continue
        breaks.extend(_operation_breaks(key, operation, new_ops[key]))
    old_schemas = old.get("components", {}).get("schemas", {})
    new_schemas = new.get("components", {}).get("schemas", {})
    old_in, old_out = _directions(old)
    new_in, new_out = _directions(new)
    for name, schema in old_schemas.items():
        if name not in new_schemas:
            breaks.append(f"removed schema {name}")
            continue
        breaks.extend(
            _schema_breaks(
                name,
                schema,
                new_schemas[name],
                is_input=name in old_in or name in new_in,
                is_output=name in old_out or name in new_out,
            )
        )
    return breaks
