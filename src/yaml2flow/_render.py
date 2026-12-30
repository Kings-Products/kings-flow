"""Turns a flow into HTML, and gives the style sheet and script it needs."""

from collections.abc import Iterator
from functools import cache

from jinja2 import Environment
from markupsafe import Markup, escape

from ._icons import ICONS
from ._layout import build_layout, fill
from ._map_render import render_map
from ._markup import HERE, Rendered, check_names, environment
from .maps import Map, MapOptions
from .model import VALUE, Flow, Options, Part, StackBy, Value

_STACK_AT = 720
_LIST_AT = 1100
# The widest a page gets, and what its two side paddings take from the width of the window.
_PAGE_WIDTH = 1480
_PAGE_PADDING = 32


def render(flow: Flow, *, prefix: str = "yf", options: Options | None = None) -> Rendered:
    """Draw a flow.

    Args:
        flow: What to draw.
        prefix: Starts every id of the markup; give each flow of a page its own.
        options: How to draw it.

    Raises:
        ValueError: The prefix, a `steps_id` or the name of an icon is not a plain name, an icon
            is used that is neither built in nor in `Flow.icons`, two cards have the same key or
            the same `steps_id`, or a `steps_id` starts with the prefix and a hyphen.
    """
    options = options or Options()
    check_names(prefix, *flow.icons, *(c.steps_id for c in flow.cards if c.steps_id))
    ids = [card.steps_id for card in flow.cards if card.steps_id]
    if any(name.startswith(f"{prefix}-") for name in ids):
        raise ValueError(f"an id for steps cannot start with {prefix}-, the ids of the drawing do")
    if len(set(ids)) != len(ids):
        raise ValueError("two cards have the same id for their steps")
    layout = build_layout(
        flow,
        options.min_width,
        options.max_width,
        options.single_width,
        options.legend_order,
    )
    macros = (
        _flow_environment()
        .get_template("flow.html")
        .make_module(
            {
                "labels": flow.labels,
                "options": options,
                "value_kind": VALUE,
                "value_part": _value_part,
                "fill": fill,
                "title_code": _title_code,
                "hook": _hook if options.style_hooks else _no_hook,
            }
        )
    )
    symbols = {**ICONS, **flow.icons}
    for name in (*_icons_used(flow), options.scroll_icon):
        if name and name not in symbols:
            raise ValueError(f"no icon named {name!r}")
    return Rendered(
        drawing=Markup(macros.drawing(prefix, layout, options, symbols)),
        listing=Markup(macros.listing(prefix, layout, options)),
    )


def page(
    flow: Flow | Map,
    *,
    prefix: str = "yf",
    options: Options | MapOptions | None = None,
    stack_at: int = _STACK_AT,
    list_at: int = _LIST_AT,
) -> str:
    """One self-contained HTML page of a flow or of a map, which loads nothing.

    Args:
        flow: What to draw.
        prefix: Starts every id of the markup.
        options: How to draw it: `Options` for a flow, `MapOptions` for a map.
        stack_at: As in `stylesheet`.
        list_at: As in `stylesheet`.

    Raises:
        TypeError: The options are not those of what is drawn.
        ValueError: As `render`, `render_map` and `stylesheet`.
    """
    expected = MapOptions if isinstance(flow, Map) else Options
    if options is not None and not isinstance(options, expected):
        raise TypeError(f"the options of a {type(flow).__name__} are {expected.__name__}")
    sheet = stylesheet(stack_at=stack_at, list_at=list_at)
    if isinstance(flow, Map):
        return (
            environment()
            .get_template("map_page.html")
            .render(
                map=flow,
                rendered=render_map(flow, prefix=prefix, options=options),
                stylesheet=sheet,
                script=script(),
            )
        )
    options = options or Options()
    return (
        _flow_environment()
        .get_template("page.html")
        .render(
            flow=flow,
            options=options,
            rendered=render(flow, prefix=prefix, options=options),
            stylesheet=sheet,
            list_hidden=_list_hidden(options, stack_at),
            script=script(),
        )
    )


def stylesheet(*, stack_at: int = _STACK_AT, list_at: int = _LIST_AT) -> str:
    """The style sheet every drawing and listing uses, flows and maps alike, once per page.

    Args:
        stack_at: Widest, in pixels, that turns a drawing into one column of cards, measured as
            its `Options.stack_by` says.
        list_at: Widest window, in pixels, that shows the list of a map in place of its drawing.

    Raises:
        ValueError: `stack_at` or `list_at` is below 0.
    """
    if stack_at < 0 or list_at < 0:
        raise ValueError("stack_at and list_at cannot be below 0")
    sheet, map_sheet = (_static("yaml2flow.css"), _static("map.css"))
    return sheet.replace(
        f"(max-width: {_STACK_AT}px)", f"(max-width: {int(stack_at)}px)"
    ) + map_sheet.replace(f"(max-width: {_LIST_AT}px)", f"(max-width: {int(list_at)}px)")


def _list_hidden(options: Options, stack_at: int) -> list[str]:
    """The media queries under which a page hides its list.

    They are those where the drawing is one column of cards, which says everything the list does.
    """
    width = stack_at
    if options.stack_by is StackBy.CONTAINER:
        width += _PAGE_PADDING
        if stack_at >= _PAGE_WIDTH:
            return ["screen"] if options.print_drawing else ["all"]
    # On paper a kept drawing is not stacked, however narrow the paper.
    screen = "screen and " if options.print_drawing else ""
    hidden = [f"{screen}(max-width: {int(width)}px)"]
    return hidden if options.print_drawing else [*hidden, "print"]


def script() -> str:
    """The script that draws the lines, once per page and after the markup."""
    return _static("yaml2flow.js") + _static("map.js")


def _static(name: str) -> str:
    return (HERE / "static" / name).read_text(encoding="utf-8")


def _icons_used(flow: Flow) -> Iterator[str | None]:
    steps = [step for card in flow.cards for step in card.steps]
    details = [
        *(d for card in flow.cards for d in card.details),
        *(d for step in steps for d in step.details),
        *(d for port in flow.ports for d in port.details),
        *(port.fact for port in flow.ports if port.fact),
    ]
    yield from (part.icon for d in details for line in (d.parts, *d.lines) for part in line)
    yield from (part.icon for edge in flow.edges for line in edge.aside for part in line)
    yield from (step.uses.icon for step in steps if step.uses)
    yield from (card.line.icon for card in flow.cards if card.line)
    yield from (v.kind.icon for edge in flow.edges for v in edge.values if isinstance(v, Value))
    yield from (port.kind.icon for port in flow.ports)


def _title_code(words: str, source: str, target: str) -> Markup:
    """The words with both titles as code; everything is escaped."""
    code = Markup("<code>{}</code>")
    return Markup(fill(str(escape(words)), source=code.format(source), target=code.format(target)))


def _said_value(value: Value, words: str) -> str:
    if not value.kind.word:
        words = words.replace("{kind} ", "").replace(" {kind}", "")
    return fill(words, value=value.text, kind=value.kind.word)


def _value_part(value: Value) -> Part:
    return Part(value.text, value.href)


def _hook(name: str, value: str) -> Markup:
    return Markup(' data-{}="{}"').format(Markup(name), value) if value else Markup("")


def _no_hook(name: str, value: str) -> str:
    return ""


@cache
def _flow_environment() -> Environment:
    found = environment()
    found.filters["said_value"] = _said_value
    return found
