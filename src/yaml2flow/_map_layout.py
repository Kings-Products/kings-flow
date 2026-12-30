"""Where the boxes and lines of a map go.

`static/map.js` repeats the vertical part when boxes are hidden or folds are opened, and the
horizontal part when the columns move, so the two must stay alike.
"""

import re
import unicodedata
from dataclasses import dataclass
from math import ceil

from ._layout import fill
from .maps import Map, MapItem, MapLink, MapPlace, Strength

WIDTH = 1070
"""Width the horizontal positions refer to; the page scales them to the room it has."""
NARROW = 730
"""The same where the room is narrower than `SMALLEST`."""
SMALLEST = 900
_TOP = 45
_GAP = 8
_BOTTOM = 24
_HEAD = 14
"""Padding and border of a box."""
_LINE = 20.3
_NOTE = 24
_FOLD = 27
_DETAIL_LINE, _DETAIL_GAP = 20, 6
_LONE_BULGE = 600
# The default places of one, two and three columns.
_PLACES = {
    1: (MapPlace(72, 260, 24, 260, bulge=66, chars=21, lone=True),),
    2: (
        MapPlace(72, 260, 24, 260, bulge=-70, chars=21),
        MapPlace(738, 260, 446, 260, bulge=66, chars=21),
    ),
    3: (
        MapPlace(20, 256, 12, 200, bulge=-16),
        MapPlace(427, 236, 265, 200, bulge=-70),
        MapPlace(814, 236, 518, 200, bulge=16),
    ),
}
_EDGE, _BETWEEN = 20, 40
# A browser may break a line after a space, or after a hyphen that a digit does not follow.
_BREAKS = re.compile(r"(?<= )|(?<=-)(?!\d)")


@dataclass(frozen=True, slots=True)
class Box:
    """An item with its height and place."""

    number: int
    item: MapItem
    y: float
    height: float


@dataclass(frozen=True, slots=True)
class Column:
    """A column as drawn; positions are percentages of the drawing."""

    key: str
    title: str
    href: str | None
    after_icon: str | None
    left: float
    width: float
    narrow_left: float
    narrow_width: float
    widest: float
    boxes: tuple[Box, ...]
    hidden: bool


@dataclass(frozen=True, slots=True)
class Line:
    """A link with its path."""

    ident: str
    """Its id in the page, unique in the map."""
    link: MapLink
    label: str
    source: int
    target: int
    path: str
    tip: str | None
    x: str
    """The horizontal positions of the path, for the script to redraw it."""
    offsets: str
    hidden: bool


@dataclass(frozen=True, slots=True)
class MapLayout:
    """Everything a map draws."""

    height: float
    columns: tuple[Column, ...]
    lines: tuple[Line, ...]
    """In the order they are painted: weak ones first, so that strong ones stay on top."""


def default_places(count: int) -> tuple[MapPlace, ...]:
    """The places of the columns of a map that gives none.

    Args:
        count: How many columns the map has.
    """
    if count in _PLACES:
        return _PLACES[count]
    if not count:
        return ()
    width = round((WIDTH - 2 * _EDGE - (count - 1) * _BETWEEN) / count, 1)
    scale = NARROW / WIDTH
    chars = max(8, int((width * SMALLEST / WIDTH - 42) / 8))
    places = []
    for number in range(count):
        left = round(_EDGE + number * (width + _BETWEEN), 1)
        if number == 0:
            bulge = -16
        elif number == count - 1:
            bulge = 16
        else:
            bulge = 6 - _BETWEEN
        narrow_left, narrow_width = round(left * scale, 1), round(width * scale, 1)
        places.append(MapPlace(left, width, narrow_left, narrow_width, bulge=bulge, chars=chars))
    return tuple(places)


def wrapped(title: str, chars: int) -> int:
    """How many lines a title takes in a box that fits `chars` characters in one.

    An East Asian wide or fullwidth character takes the room of two.
    """
    lines, used = 1, 0
    for part in _BREAKS.split(title):
        length = _columns(part.rstrip())
        if used and used + length > chars:
            lines, used = lines + 1, 0
        if length > chars:
            lines += ceil(length / chars) - 1
            used = (length - 1) % chars + 1
        else:
            used += _columns(part)
    return lines


def _columns(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text)


def _height(item: MapItem, chars: int) -> float:
    lines = len(item.lines) or wrapped(item.title, chars)
    below = _DETAIL_GAP + _DETAIL_LINE * len(item.details) if item.details else 0
    extra = (_FOLD if item.files else 0) + (_NOTE if item.note else 0) + below
    return round(_HEAD + _LINE * lines + extra, 1)


def _stack(heights: list[list[float]]) -> tuple[list[list[float]], float]:
    """The top of every box, each column spread over the height of the tallest one."""
    inner = max((sum(h) + _GAP * max(len(h) - 1, 0) for h in heights), default=0)
    tops: list[list[float]] = []
    for found in heights:
        tops.append([])
        if not found:
            continue
        free = inner - sum(found) - _GAP * (len(found) - 1)
        y = _TOP + free / (2 * len(found))
        for tall in found:
            tops[-1].append(y)
            y += tall + _GAP + free / len(found)
    return tops, inner


def build_map_layout(map_: Map, prefix: str) -> MapLayout:
    """Give every box of a map its place and every link its path.

    Args:
        map_: A map whose keys are unique and whose links name its items.
        prefix: Starts the id of each line.
    """
    places = [
        column.place or default
        for column, default in zip(map_.columns, default_places(len(map_.columns)), strict=True)
    ]
    heights = [
        [_height(item, place.chars) for item in column.items]
        for column, place in zip(map_.columns, places, strict=True)
    ]
    # A box that starts hidden still has the place it would take with all the others.
    every, _ = _stack(heights)
    shown, inner = _stack(
        [
            [tall for item, tall in zip(column.items, found, strict=True) if not item.hidden]
            for column, found in zip(map_.columns, heights, strict=True)
        ]
    )
    columns, boxes, spans = [], {}, {}
    number = 0
    for at, (column, place, found, full, tops) in enumerate(
        zip(map_.columns, places, heights, every, shown, strict=True)
    ):
        if not column.items:
            continue
        visible = iter(tops)
        drawn = []
        for item, tall, top in zip(column.items, found, full, strict=True):
            y = top if item.hidden else next(visible)
            box = Box(number, item, round(y, 1), tall)
            boxes[item.key] = box
            spans[item.key] = at, place
            drawn.append(box)
            number += 1
        widest = place.widest
        columns.append(
            Column(
                column.key,
                column.title,
                column.href,
                column.after_icon,
                left=round(100 * place.left / WIDTH, 3),
                width=round(100 * place.width / WIDTH, 3),
                narrow_left=round(100 * place.narrow_left / NARROW, 3),
                narrow_width=round(100 * place.narrow_width / NARROW, 3),
                widest=round(SMALLEST * place.width / WIDTH, 1) if widest is None else widest,
                boxes=tuple(drawn),
                hidden=all(item.hidden for item in column.items),
            )
        )
    lines = _lines(map_, prefix, boxes, spans)
    return MapLayout(round(_TOP + inner + _BOTTOM, 1), tuple(columns), lines)


def _lines(
    map_: Map, prefix: str, boxes: dict[str, Box], spans: dict[str, tuple[int, MapPlace]]
) -> tuple[Line, ...]:
    """Route the links. Each gets its own point on the side of both boxes it joins."""
    ordered = sorted(enumerate(map_.links), key=lambda pair: pair[1].strength != Strength.WEAK)
    ends: dict[tuple[str, str], list[tuple[float, int, str]]] = {}
    sides = {}
    for number, link in ordered:
        (column_a, a), (column_b, b) = spans[link.source], spans[link.target]
        if column_a == column_b:
            side_a = side_b = "r" if a.lone or a.bulge > 0 else "l"
        else:
            side_a, side_b = ("r", "l") if a.left < b.left else ("l", "r")
        sides[number] = side_a, side_b
        ends.setdefault((link.source, side_a), []).append((boxes[link.target].y, number, "a"))
        ends.setdefault((link.target, side_b), []).append((boxes[link.source].y, number, "b"))
    shift = {}
    for found in ends.values():
        gap = min(6, 24 / len(found))
        for position, (_, number, end) in enumerate(sorted(found)):
            shift[number, end] = round((position - (len(found) - 1) / 2) * gap, 2)
    titles = {key: box.item.title for key, box in boxes.items()}
    lines = []
    for number, link in ordered:
        source, target = boxes[link.source], boxes[link.target]
        (column_a, a), (column_b, b) = spans[link.source], spans[link.target]
        side_a, side_b = sides[number]
        x1 = a.left + a.width if side_a == "r" else a.left
        x2 = b.left + b.width + 3 if side_b == "r" else b.left - 3
        middle = _HEAD / 2 + _LINE / 2
        y1 = round(source.y + middle + shift[number, "a"], 1)
        y2 = round(target.y + middle + shift[number, "b"], 1)
        if column_a != column_b:
            half = (x2 - x1) / 2
            c1, c2 = x1 + half, x2 - half
        else:
            out = _bulge(a, abs(y1 - y2), number)
            c1, c2 = x1 + out, x2 + out
        head = -1 if side_b == "r" else 1
        tip = None
        if link.strength == Strength.STRONG:
            tip = f"M{x2 - 6 * head} {y2 - 4:.1f}L{x2} {y2}L{x2 - 6 * head} {y2 + 4:.1f}"
        words = map_.labels.weak if link.strength == Strength.WEAK else map_.labels.strong
        lines.append(
            Line(
                ident=f"{prefix}-{number}",
                link=link,
                label=link.label
                or fill(words, source=titles[link.source], target=titles[link.target]),
                source=source.number,
                target=target.number,
                path=f"M{x1} {y1}C{c1} {y1} {c2} {y2} {x2} {y2}",
                tip=tip,
                x=f"{x1} {c1} {c2} {x2} {head}",
                offsets=f"{shift[number, 'a']} {shift[number, 'b']}",
                hidden=source.item.hidden or target.item.hidden,
            )
        )
    return tuple(lines)


def _bulge(place: MapPlace, distance: float, number: int) -> float:
    """How far a line between two boxes of one column leaves it."""
    if place.lone:
        return round(min(_LONE_BULGE, 14 + distance * 0.8), 1)
    side = 1 if place.bulge > 0 else -1
    return side * round(min(abs(place.bulge) + number % 3 * 2, 14 + distance / 9), 1)
