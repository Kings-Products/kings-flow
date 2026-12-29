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


class StackBy(StrEnum):
    """Whose width turns a drawing into one column of cards."""

    CONTAINER = "container"
    """The width of the drawing itself."""
    VIEWPORT = "viewport"
    """The width of the window."""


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
    lines: tuple[tuple[Part, ...], ...] = ()
    """Further lines of the same entry."""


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
    name: str = ""
    """The full accessible name of the button of a tag that expands, in place of its text; include
    the visible text in it."""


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
    """Shown on hover, and written as a line among the facts of the card."""
    legend: str = ""
    tooltip: str = ""
    """Shown on hover only, in place of `title`."""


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
    link_name: str = ""
    """The full accessible name of the link of `href`, in place of what the card shows; include
    the visible title in it."""
    steps_id: str = ""
    """The id of its list of steps, in place of a numbered one, under the same rule as a prefix.
    The ids of what the tags of its steps expand start with it and `-if-`. It must be unique in
    the page."""
    count_empty: bool = False
    """Without steps, it still says it has none and opens like the others."""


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
    """Shown under the values, and among the facts of the target."""
    aside: tuple[tuple[Part, ...], ...] = ()
    """Further notes, one per line, shown in what the marker opens and not in the listing."""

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
    """Shown in what the port opens, and after its name among the facts of its card."""
    fact: Detail | None = None
    """The line the facts of its card give it, in place of the one built from `name`, `kind`,
    `note` and `details`."""
    name_note: str = ""
    """Written in brackets at the end of its accessible name and tooltip, certain or not. Empty,
    an uncertain port gets `Labels.uncertain` there and a certain one nothing."""


@dataclass(frozen=True, slots=True)
class Labels:
    """The words of the legend, of the facts written in a card and of what a marker or port opens.

    `{card}`, `{kind}`, `{source}`, `{target}`, `{value}` and `{order}` are replaced by the title,
    label, text or list they name.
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
    colon: str = ":"
    """What separates a label from what follows it on the same line, in text and in accessible
    names."""
    uncertain_note: str = ""
    """What a marker or port that is uncertain says, in place of `uncertain_mark: uncertain`."""
    said_value: str = "{value}"
    """A value in the accessible name of a marker; `{kind}` is the `word` of its kind."""
    view_name: str = "Graph; scrolls sideways when wider than the page"
    """The accessible name of the part that scrolls."""
    drawing_name: str = "Cards in order: {order}"
    """The accessible name of the drawing."""
    scroll_hint: str = "Scroll sideways for more"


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
        stacked_facts: Whether each line of what a card receives and passes on writes its label
            and mark on a first line of their own, without `Labels.colon`.
        code_titles: Whether the heading of what a marker opens writes the titles as code.
        legend_order: Legend entries, by the text the legend shows beside each sample, that come
            in this order, in the places they hold.
        scroll_icon: Icon after the words that say the drawing scrolls.
        turn_at_target: Changes how lines that skip a column are routed. Each turns down next to
            its target instead of where the gap before it starts; the lines of a gap between
            columns are counted apart for those leaving the column on its left and those reaching
            the column on its right, ports and edges together, with no extra place for entering
            ports. In a crowded gap a line of each side may touch.
        print_drawing: Whether paper gets the drawing as the screen shows it, instead of one
            column of cards with every step. The buttons and the scroll hint are left out, and
            what is wider than the paper is cut off.
        stack_by: Whose width turns the drawing into one column of cards; the width itself is
            the `stack_at` of `stylesheet`.
        style_hooks: Marks what a sheet cannot select otherwise: `data-icon`, with the name of
            the icon, on the parts of a text that have one and on the value sample of the legend,
            and `data-row` (`name`, `card`) on the two rows the library writes in what a port
            opens.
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
    stacked_facts: bool = False
    code_titles: bool = False
    legend_order: tuple[str, ...] = ()
    scroll_icon: str = ""
    turn_at_target: bool = False
    print_drawing: bool = False
    stack_by: StackBy = StackBy.CONTAINER
    style_hooks: bool = False
