"""The data a map is made of: items in columns and the lines between them.

Every text is plain: it is escaped when drawn.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum

from .model import Part, Tone


class Strength(StrEnum):
    """How much a link says."""

    STRONG = "strong"
    """A solid line with an arrow tip, always drawn."""
    WEAK = "weak"
    """A dashed line with no tip, drawn while weak links are shown or an end of it is pointed at."""


@dataclass(frozen=True, slots=True)
class MapPlace:
    """Where a column goes.

    The drawing is 1070 wide, and 730 wide where the room is narrower than 900 pixels; both are
    scaled to the room there is.

    Args:
        left: Left edge, in a drawing 1070 wide.
        width: Width, in a drawing 1070 wide.
        narrow_left: Left edge, in a drawing 730 wide.
        narrow_width: Width, in a drawing 730 wide.
        widest: Most pixels the column takes in the narrow drawing; None for its width in a
            drawing 900 wide.
        bulge: How far a line between two items of the column leaves it at most, in units of the
            drawing: to the right when positive, to the left when negative.
        chars: Characters of a title that surely fit in one line of an item, from which the height
            of the item is computed.
        lone: Lines between items of the column leave it to the right as far as their ends are
            apart, for a column with the drawing to itself; `bulge` is then not used.
    """

    left: float
    width: float
    narrow_left: float
    narrow_width: float
    widest: float | None = None
    bulge: float = 16
    chars: int = 20
    lone: bool = False


@dataclass(frozen=True, slots=True)
class MapItem:
    """A box of a map; `key` is what the links name it by, unique in the whole map."""

    key: str
    title: str
    href: str | None = None
    icon: str | None = None
    """Before the title."""
    after_icon: str | None = None
    """After the title, at the end of its line."""
    tooltip: str = ""
    """The `title` attribute of the title."""
    code: bool = False
    """Whether the title is written as code."""
    lines: tuple[str, ...] = ()
    """The title already broken in lines, shown instead of `title` in the drawing."""
    note: str = ""
    """A small line below the title, such as where the item comes from."""
    details: tuple[tuple[str, str], ...] = ()
    """Smaller lines below, each a word and a text shown as code; either may be empty."""
    files: tuple[Part, ...] = ()
    """Files listed in a fold of the box."""
    classes: tuple[str, ...] = ()
    """Plain class names of the box, for the style sheet of the page."""
    tone: Tone | None = None
    hidden: bool = False
    """Whether the box starts hidden, with its lines."""
    data: Mapping[str, str] = field(default_factory=dict)
    """`data-*` attributes of the box and of its entry in the list, for a script or a style sheet
    of the page. A name is lower case letters, digits, `-` and `_`; `node`, `key`, `h` and names
    that start with `yf` are those of the library."""


@dataclass(frozen=True, slots=True)
class MapColumn:
    """The items of one kind.

    A column with no item is not drawn, but it counts for the default places of the others.
    """

    key: str
    title: str
    items: tuple[MapItem, ...] = ()
    href: str | None = None
    """Makes the title a link."""
    after_icon: str | None = None
    """After a title that is a link."""
    place: MapPlace | None = None
    """None for the default place of a column in this position."""


@dataclass(frozen=True, slots=True)
class MapLink:
    """A line from one item to another, which opens what it says when clicked.

    What it opens is, in this order: the element of the page with the id `ident`, the lines of
    `said`, or its label.
    """

    source: str
    target: str
    strength: Strength = Strength.STRONG
    label: str = ""
    """Its accessible name; empty for `MapLabels.strong` or `MapLabels.weak`."""
    href: str | None = None
    """Makes the line a link; a plain click still opens it."""
    ident: str = ""
    """The id of an element the page holds, which the script copies into what the line opens.
    When the page has no such element, the line opens `said` or its label. It cannot start with
    the prefix of the map and a hyphen."""
    said: tuple[tuple[Part, ...], ...] = ()
    """What the line opens, one paragraph per tuple."""


@dataclass(frozen=True, slots=True)
class MapLabels:
    """The words of a map.

    `{source}`, `{target}`, `{label}`, `{name}` and `{count}` are replaced by the title, label,
    name or number they name.
    """

    strong: str = "{source} calls {target}"
    weak: str = "{source} mentions {target}"
    opens: str = "{label}: details"
    """The accessible name of a line."""
    dialog: str = "Details"
    """The accessible name of what a line opens."""
    close: str = "Close"
    lines_here: str = "{count} lines here"
    file: str = "{count} file"
    files: str = "{count} files"
    drawing: str = "Lines of {name}"
    strong_list: str = "Calls"
    weak_list: str = "Only mentions"
    """With `strong_list`, the headings of the list and the words of the legend."""
    show_weak: str = "Show mentions"
    """The button that shows the weak links."""


@dataclass(frozen=True, slots=True)
class Map:
    """Items in columns and the links between them.

    Args:
        columns: From left to right.
        links: Who relates to whom.
        name: Title of the page.
        description: Text under the title of the page.
        icons: SVG content of symbols of your own, by name, drawn in a `0 0 24 24` view box.
            This is trusted input, written into the page as it is: never pass text you did not
            write.
        labels: Words of the map.
    """

    columns: tuple[MapColumn, ...]
    links: tuple[MapLink, ...] = ()
    name: str = ""
    description: str = ""
    icons: Mapping[str, str] = field(default_factory=dict)
    labels: MapLabels = MapLabels()


@dataclass(frozen=True, slots=True)
class MapOptions:
    """How a map is drawn.

    Args:
        show_weak: Whether weak links start shown.
        listing: Whether the list is rendered; with it, narrow windows and paper show the list in
            place of the drawing. Insert `Rendered.listing` right after `Rendered.drawing`.
            A page that omits it must say the same elsewhere for readers without the script, and
            hide the drawing from them in a room narrower than 900 pixels: there the columns move
            closer and only the script draws the lines again to meet them.
        legend: Whether a map with weak links has, above its drawing, a legend of the two lines
            and a button that shows the weak ones. A page with its own turns it off.
    """

    show_weak: bool = False
    listing: bool = True
    legend: bool = True
