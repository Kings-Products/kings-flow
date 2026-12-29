"""The data a flow is made of. Every text is plain: it is escaped when drawn."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum


class LineStyle(StrEnum):
    """How the line of an edge is drawn."""

    SOLID = "solid"
    DOTTED = "dotted"
    """A shortcut past a card in between. It places a card only when nothing else orders the two,
    and it is not listed under `Needs`."""
    DASHED = "dashed"


class Tone(StrEnum):
    """The colour or stroke of a card with a head line, and of its legend swatch."""

    AMBER = "amber"
    BLUE = "blue"
    SLATE = "slate"
    ACCENT = "accent"
    DASHED = "dashed"
    PLAIN = "plain"


class PortSide(StrEnum):
    """Whether something enters the flow or leaves it."""

    IN = "in"
    OUT = "out"


@dataclass(frozen=True, slots=True)
class Part:
    """A piece of a line: a text, maybe code, a link or with an icon."""

    text: str
    href: str | None = None
    code: bool = False
    icon: str | None = None


@dataclass(frozen=True, slots=True)
class Detail:
    """A line of a card or step; an empty label shows the parts alone."""

    label: str
    parts: tuple[Part, ...] = ()
    mark: str = ""
    """A dashed mark after the label."""


@dataclass(frozen=True, slots=True)
class Tag:
    """A small mark on a card or step, explained by `legend` when it has one."""

    text: str
    legend: str
    title: str = ""
    expands: bool = False
    """The tag is a button that shows `title` below it."""
    sample: str = ""
    """What the legend entry shows instead of `text`, for a legend that covers several texts."""


@dataclass(frozen=True, slots=True)
class Step:
    """A numbered step of a card."""

    text: str
    uses: Part | None = None
    tags: tuple[Tag, ...] = ()
    details: tuple[Detail, ...] = ()
    href: str | None = None


@dataclass(frozen=True, slots=True)
class HeadLine:
    """A line under the title of a card, with an icon and a tone."""

    text: str
    icon: str | None = None
    tone: Tone | None = None
    title: str = ""
    legend: str = ""


@dataclass(frozen=True, slots=True)
class Card:
    """A card; `key` is what the edges and ports name it by."""

    key: str
    title: str
    description: str | None = None
    tags: tuple[Tag, ...] = ()
    details: tuple[Detail, ...] = ()
    steps: tuple[Step, ...] = ()
    line: HeadLine | None = None
    href: str | None = None
    """Makes the head of a card without steps a link."""
    open: bool | None = None
    """Whether the steps start shown; None follows `Options.open`."""


@dataclass(frozen=True, slots=True)
class Kind:
    """What a value or port is."""

    key: str
    label: str
    """The legend entry; on a port it is also written above the name."""
    icon: str = "value"
    large: bool = False
    """An edge with a value of this kind takes the larger marker, with its icon."""
    word: str = ""
    """Written beside each of its values in what a marker opens."""


VALUE = Kind("value", "value passed on", "value")
FILE = Kind("file", "file passed on", "file", large=True)
PORT_VALUE = Kind("value", "Value", "value")


@dataclass(frozen=True, slots=True)
class Value:
    """Something an edge passes on."""

    text: str
    kind: Kind = VALUE
    href: str | None = None
    note: str = ""


@dataclass(frozen=True, slots=True)
class Edge:
    """`target` comes after `source`, which may pass it values."""

    source: str
    target: str
    values: tuple[Value | str, ...] = ()
    line: LineStyle = LineStyle.SOLID
    uncertain: bool = False
    note: str = ""
    """Shown under the values."""

    def __post_init__(self) -> None:
        """Refuse a text, which would be read as one value per character."""
        if isinstance(self.values, str):
            raise TypeError("values is a tuple of values, not a text")


@dataclass(frozen=True, slots=True)
class Port:
    """Something that enters a card from outside the flow, or leaves the flow from it."""

    card: str
    side: PortSide
    name: str
    kind: Kind = PORT_VALUE
    uncertain: bool = False
    details: tuple[Detail, ...] = ()
    note: str = ""


@dataclass(frozen=True, slots=True)
class Labels:
    """The words of the legend, of the facts written in a card and of what a marker or port opens.

    `{card}`, `{kind}`, `{source}` and `{target}` are replaced by the title or label they name.
    """

    after: str = "comes after"
    dotted: str = "passed on past a card in between"
    dashed: str = "another path"
    port_in: str = "comes from outside"
    port_out: str = "leaves the flow"
    uncertain_mark: str = "possible"
    uncertain: str = "only a possibility"
    note_only: str = "has a note"
    needs: str = "Needs"
    also_after: str = "Also after"
    cycle: str = "closes a cycle"
    receives: str = "Receives from {card}"
    passes: str = "Passes to {card}"
    note: str = "Note from {card}"
    from_outside: str = "From outside · {kind}"
    out: str = "Out · {kind}"
    receives_block: str = "receives"
    passes_block: str = "passes on"
    passing: str = "{source} passes to {target}"
    may_pass: str = "{source} may pass to {target}"
    name: str = "Name"
    used_by: str = "Used by"
    leaves_from: str = "Leaves from"


@dataclass(frozen=True, slots=True)
class Flow:
    """Cards and what links them.

    Args:
        cards: In the order they take inside a column.
        edges: Who comes after whom.
        ports: What enters or leaves, drawn at the sides.
        name: Title of the page.
        description: Text under the title of the page.
        trigger: What starts the flow, shown on the page.
        icons: SVG content of symbols of your own, by name, drawn in a `0 0 24 24` view box.
            This is trusted input, written into the page as it is: never pass text you did not
            write.
        labels: Words of the legend.
    """

    cards: tuple[Card, ...]
    edges: tuple[Edge, ...] = ()
    ports: tuple[Port, ...] = ()
    name: str = ""
    description: str = ""
    trigger: tuple[str, ...] = ()
    icons: Mapping[str, str] = field(default_factory=dict)
    labels: Labels = Labels()


@dataclass(frozen=True, slots=True)
class Options:
    """How a flow is drawn.

    Args:
        open: Whether cards start with their steps shown.
        zoom: Whether the zoom buttons are drawn.
        steps: Whether the cards of the drawing hold their steps; the listing always does.
        highlight: Whether pointing at a card highlights its lines.
        min_width: Smallest width of a card, in pixels.
        max_width: Largest width of a card, in pixels.
        single_width: Width of the card of a flow that has only one.
        expand_all: Whether the button that expands and collapses every card is drawn.
        blocks: Whether the facts of a card are grouped into what it receives and passes on.
        own_lanes: Whether each line that skips a column has a lane of its own.
        flip_popover: Whether what a marker opens goes above it when there is no room below.
    """

    open: bool = True
    zoom: bool = True
    steps: bool = True
    highlight: bool = True
    min_width: int = 212
    max_width: int = 300
    single_width: int = 360
    expand_all: bool = True
    blocks: bool = False
    own_lanes: bool = False
    flip_popover: bool = False
