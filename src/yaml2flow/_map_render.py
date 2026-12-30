"""Turns a map into HTML."""

import re

from markupsafe import Markup

from ._icons import ICONS
from ._layout import fill
from ._map_layout import build_map_layout
from ._markup import Rendered, check_names, environment
from .maps import Map, MapOptions, Strength

_DATA_NAME = re.compile(r"[a-z][a-z0-9_-]*")
_OWN_DATA = ("node", "key", "h")


def render_map(map_: Map, *, prefix: str = "yf", options: MapOptions | None = None) -> Rendered:
    """Draw a map.

    The style sheet and the script are those of `stylesheet` and `script`.

    Args:
        map_: What to draw. It is drawn whatever its size: whether it can still be read is for
            the caller to decide.
        prefix: Starts every id of the markup; give each map and flow of a page its own.
        options: How to draw it.

    Raises:
        ValueError: The prefix, a class or the name of an icon is not a plain name, a name of
            `MapItem.data` is not one or is the library's, an icon is used that is neither built
            in nor in `Map.icons`, two columns or two items have the same key, a link names no
            item, or its `ident` starts with the prefix and a hyphen.
    """
    options = options or MapOptions()
    _check(map_, prefix)
    symbols = {**ICONS, **map_.icons}
    layout = build_map_layout(map_, prefix)
    macros = (
        environment()
        .get_template("map.html")
        .make_module({"labels": map_.labels, "options": options, "fill": fill})
    )
    weak = any(link.strength == Strength.WEAK for link in map_.links)
    return Rendered(
        drawing=Markup(macros.drawing(prefix, map_, layout, symbols, options.legend and weak)),
        listing=Markup(macros.listing(prefix, map_, layout) if options.listing else ""),
    )


def _check(map_: Map, prefix: str) -> None:
    items = [item for column in map_.columns for item in column.items]
    check_names(prefix, *map_.icons, *(name for item in items for name in item.classes))
    for what, keys in (
        ("columns", [column.key for column in map_.columns]),
        ("items", [item.key for item in items]),
    ):
        if len(set(keys)) != len(keys):
            raise ValueError(f"two {what} have the same key")
    for name in (name for item in items for name in item.data):
        if not _DATA_NAME.fullmatch(name) or name in _OWN_DATA or name.startswith("yf"):
            raise ValueError(f"not a name for data of an item: {name!r}")
    if any(link.ident.startswith(f"{prefix}-") for link in map_.links):
        raise ValueError(f"an ident cannot start with {prefix}-, the ids of the drawing do")
    known = {item.key for item in items}
    for link in map_.links:
        for end in (link.source, link.target):
            if end not in known:
                raise ValueError(f"a link names no item: {end!r}")
    used = [
        *(name for item in items for name in (item.icon, item.after_icon)),
        *(column.after_icon for column in map_.columns),
        *(part.icon for item in items for part in item.files),
        *(part.icon for link in map_.links for line in link.said for part in line),
    ]
    symbols = {**ICONS, **map_.icons}
    for name in used:
        if name and name not in symbols:
            raise ValueError(f"no icon named {name!r}")
