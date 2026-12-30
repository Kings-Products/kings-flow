"""yaml2flow: draws a flow of cards, or a map of who relates to whom, as self-contained HTML."""

from importlib.metadata import PackageNotFoundError, version

from ._links import TrustedLink
from ._map_render import render_map
from ._markup import Rendered
from ._reader import FlowError, read_file, read_flow
from ._render import page, render, script, stylesheet
from .maps import Map, MapColumn, MapItem, MapLabels, MapLink, MapOptions, MapPlace, Strength
from .model import (
    FILE,
    PORT_VALUE,
    VALUE,
    Card,
    Detail,
    Edge,
    Flow,
    HeadLine,
    Kind,
    Labels,
    LineStyle,
    Options,
    Part,
    Port,
    PortSide,
    StackBy,
    Step,
    Tag,
    Tone,
    Value,
)

try:
    __version__ = version("yaml2flow")
except PackageNotFoundError:
    __version__ = "0.0.0"

__all__ = [
    "FILE",
    "PORT_VALUE",
    "VALUE",
    "Card",
    "Detail",
    "Edge",
    "Flow",
    "FlowError",
    "HeadLine",
    "Kind",
    "Labels",
    "LineStyle",
    "Map",
    "MapColumn",
    "MapItem",
    "MapLabels",
    "MapLink",
    "MapOptions",
    "MapPlace",
    "Options",
    "Part",
    "Port",
    "PortSide",
    "Rendered",
    "StackBy",
    "Step",
    "Strength",
    "Tag",
    "Tone",
    "TrustedLink",
    "Value",
    "page",
    "read_file",
    "read_flow",
    "render",
    "render_map",
    "script",
    "stylesheet",
]
