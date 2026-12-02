"""The application's colors, read from the frontend's tokens.css rather than
written here (CLAUDE.md: no hex value outside tokens.css; design
add-link-previews D11).

Only the first `:root` block is read: the day skin. The night skin is a
second block, scoped to `[data-skin="night"]`, and nothing the backend draws
wears it. `var()` references are resolved, so `--plate: var(--paper-raised)`
yields the paper's hex.

The backend image does not carry the frontend; deploy/Dockerfile copies this
one file to the same place relative to `app/`, so the path below holds in the
repository and in the image alike.
"""

import functools
import re
from pathlib import Path

TOKENS_CSS = Path(__file__).resolve().parents[2] / "frontend" / "src" / "tokens.css"

_COMMENT = re.compile(r"/\*.*?\*/", re.S)
_DECLARATION = re.compile(r"(--[\w-]+)\s*:\s*([^;]+);")
_VAR = re.compile(r"^var\(\s*(--[\w-]+)\s*(?:,[^)]*)?\)$")
_HEX = re.compile(r"^#([0-9a-fA-F]{6})$")

RGB = tuple[int, int, int]


@functools.cache
def tokens() -> dict[str, str]:
    """The day skin's custom properties, `var()` resolved."""
    css = _COMMENT.sub("", TOKENS_CSS.read_text())
    start = css.find(":root")
    if start < 0:
        raise RuntimeError(f"{TOKENS_CSS} has no :root block")
    open_brace = css.index("{", start)
    block = css[open_brace + 1 : css.index("}", open_brace)]
    raw = {name: value.strip() for name, value in _DECLARATION.findall(block)}

    def resolve(name: str, seen: frozenset[str] = frozenset()) -> str:
        if name in seen:
            raise RuntimeError(f"tokens.css: {name} refers to itself")
        value = raw[name]
        reference = _VAR.match(value)
        return resolve(reference.group(1), seen | {name}) if reference else value

    return {name: resolve(name) for name in raw}


def color(name: str) -> RGB:
    """A token's color as RGB. Raises where the token is missing or is not a
    plain six-digit hex, so a renamed token fails loudly, never as a guess."""
    value = tokens().get(name)
    if value is None:
        raise KeyError(f"tokens.css has no {name}")
    match = _HEX.match(value)
    if match is None:
        raise ValueError(f"tokens.css {name} is {value!r}, not a #rrggbb color")
    digits = match.group(1)
    return (int(digits[0:2], 16), int(digits[2:4], 16), int(digits[4:6], 16))
