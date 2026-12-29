"""Turns a flow into HTML, and gives the style sheet and script it needs."""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup

from ._icons import ICONS
from ._layout import build_layout, fill
from ._links import safe_href
from .model import VALUE, Flow, Options, Part, Value

_HERE = Path(__file__).parent
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")


@dataclass(frozen=True, slots=True)
class Rendered:
    """The markup of one flow; both are safe to insert into a template as they are."""

    drawing: Markup
    listing: Markup
    """The same content as a plain list, complete without the script."""


def render(flow: Flow, *, prefix: str = "kf", options: Options | None = None) -> Rendered:
    """Draw a flow.

    Args:
        flow: What to draw.
        prefix: Starts every id of the markup; give each flow of a page its own.
        options: How to draw it.

    Raises:
        ValueError: The prefix or the name of an icon is not a plain name, an icon is used that
            is neither built in nor in `Flow.icons`, or two cards have the same key.
    """
    options = options or Options()
    for name in (prefix, *flow.icons):
        if not _NAME.fullmatch(name):
            raise ValueError(f"not a plain name: {name!r}")
    layout = build_layout(flow, options.min_width, options.max_width, options.single_width)
    macros = (
        _environment()
        .get_template("flow.html")
        .make_module(
            {"labels": flow.labels, "value_kind": VALUE, "value_part": _value_part, "fill": fill}
        )
    )
    symbols = {**ICONS, **flow.icons}
    for name in _icons_used(flow):
        if name and name not in symbols:
            raise ValueError(f"no icon named {name!r}")
    return Rendered(
        drawing=Markup(macros.drawing(prefix, layout, options, symbols)),
        listing=Markup(macros.listing(prefix, layout, options)),
    )


def page(flow: Flow, *, prefix: str = "kf", options: Options | None = None) -> str:
    """One self-contained HTML page of a flow, which loads nothing.

    Args:
        flow: What to draw.
        prefix: Starts every id of the markup.
        options: How to draw it.

    Raises:
        ValueError: As `render`.
    """
    options = options or Options()
    return (
        _environment()
        .get_template("page.html")
        .render(
            flow=flow,
            options=options,
            rendered=render(flow, prefix=prefix, options=options),
            stylesheet=stylesheet(),
            script=script(),
        )
    )


def stylesheet() -> str:
    """The style sheet every drawing and listing uses, once per page."""
    return (_HERE / "static" / "kings_flow.css").read_text(encoding="utf-8")


def script() -> str:
    """The script that draws the lines, once per page and after the markup."""
    return (_HERE / "static" / "kings_flow.js").read_text(encoding="utf-8")


def _icons_used(flow: Flow) -> Iterator[str | None]:
    steps = [step for card in flow.cards for step in card.steps]
    details = [
        *(d for card in flow.cards for d in card.details),
        *(d for step in steps for d in step.details),
        *(d for port in flow.ports for d in port.details),
    ]
    yield from (part.icon for d in details for part in d.parts)
    yield from (step.uses.icon for step in steps if step.uses)
    yield from (card.line.icon for card in flow.cards if card.line)
    yield from (v.kind.icon for edge in flow.edges for v in edge.values if isinstance(v, Value))
    yield from (port.kind.icon for port in flow.ports)


def _value_part(value: Value) -> Part:
    return Part(value.text, value.href)


@cache
def _environment() -> Environment:
    environment = Environment(
        loader=FileSystemLoader(_HERE / "templates"),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    environment.filters["safe_href"] = safe_href
    return environment
