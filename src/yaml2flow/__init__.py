"""yaml2flow: draws a flow of cards as self-contained HTML."""

from importlib.metadata import PackageNotFoundError, version

from ._links import TrustedLink
from ._reader import FlowError, read_flow
from ._render import Rendered, page, render, script, stylesheet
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
    "Options",
    "Part",
    "Port",
    "PortSide",
    "Rendered",
    "StackBy",
    "Step",
    "Tag",
    "Tone",
    "TrustedLink",
    "Value",
    "page",
    "read_flow",
    "render",
    "script",
    "stylesheet",
]
