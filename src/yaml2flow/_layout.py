"""Places the cards in columns, one after the deepest card each depends on."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

from .model import VALUE, Card, Detail, Edge, Flow, Kind, LineStyle, Part, PortSide, Tag, Value

_CHAR_WIDTH = 8.6
_PADDING = 32
_STRENGTH = (LineStyle.SOLID, LineStyle.DASHED, LineStyle.DOTTED)


class LegendKind(StrEnum):
    """What a legend entry shows a sample of."""

    SWATCH = "swatch"
    TAG = "tag"
    LINE = "line"
    VALUE = "value"
    KIND = "kind"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True, slots=True)
class LegendItem:
    """An entry of the legend."""

    kind: LegendKind
    label: str
    text: str = ""
    icon: str = ""
    style: str = ""
    """The tone of a swatch, or the style of a line."""


@dataclass(frozen=True, slots=True)
class Node:
    """A card placed in the graph."""

    card: Card
    number: int
    column: int
    needs: tuple[Detail, ...]
    """What it comes after, in words; its head line title too."""
    receives: tuple[Detail, ...]
    passes: tuple[Detail, ...]


@dataclass(frozen=True, slots=True)
class Line:
    """A drawn edge, between the numbers of two cards."""

    source: int
    target: int
    edge: Edge
    values: tuple[Value, ...]
    marker: Kind | None
    """The kind whose icon the marker takes; None when there is nothing to open."""


@dataclass(frozen=True, slots=True)
class Terminal:
    """A drawn port."""

    number: int
    """Number of its card."""
    side: PortSide
    name: str
    kind: Kind
    uncertain: bool
    details: tuple[Detail, ...]
    note: str
    name_note: str


@dataclass(frozen=True, slots=True)
class Layout:
    """Where everything goes."""

    nodes: tuple[Node, ...]
    columns: tuple[tuple[Node, ...], ...]
    lines: tuple[Line, ...]
    """In the order the script draws them: by target, column after column."""
    entries: tuple[Terminal, ...]
    exits: tuple[Terminal, ...]
    width: int
    legend: tuple[LegendItem, ...]
    order: str
    """The titles in column order, for who does not see the drawing."""


def build_layout(
    flow: Flow,
    min_width: int,
    max_width: int,
    single_width: int,
    legend_order: Sequence[str] = (),
) -> Layout:
    """Lay a flow out.

    An edge or port that names no card is ignored, and so is, for the columns, an edge that closes
    a cycle. Two edges between the same cards are one, with the values of both.

    Raises:
        ValueError: Two cards have the same key.
    """
    cards = flow.cards
    numbers = {card.key: number for number, card in enumerate(cards)}
    if len(numbers) != len(cards):
        raise ValueError("two cards have the same key")
    found = _edges(flow.edges, numbers)
    depth = _depths(_order(cards, found))
    drawn = [e for e in found if depth[e.source] < depth[e.target]]
    nodes = tuple(
        Node(card, number, depth[card.key], *_links(card, found, flow, numbers, depth))
        for number, card in enumerate(cards)
    )
    count = max(depth.values(), default=0) + 1
    columns = tuple(tuple(n for n in nodes if n.column == at) for at in range(count))
    lines = tuple(
        Line(numbers[e.source], node.number, e, e.values, _marker(e, flow.labels.note_only))
        for column in columns
        for node in column
        for e in drawn
        if e.target == node.card.key
    )
    terminals = [
        Terminal(
            numbers[p.card],
            p.side,
            p.name,
            p.kind,
            p.uncertain,
            p.details,
            p.note,
            p.name_note or (flow.labels.uncertain if p.uncertain else ""),
        )
        for p in flow.ports
        if p.card in numbers
    ]
    return Layout(
        nodes=nodes,
        columns=columns,
        lines=lines,
        entries=tuple(t for t in terminals if t.side is PortSide.IN),
        exits=tuple(t for t in terminals if t.side is PortSide.OUT),
        width=_width(cards, min_width, max_width, single_width),
        legend=_ordered(_legend(flow, lines, terminals), legend_order),
        order=", ".join(node.card.title for column in columns for node in column),
    )


def _edges(edges: Sequence[Edge], numbers: dict[str, int]) -> list[Edge]:
    found: dict[tuple[str, str], Edge] = {}
    for edge in edges:
        if edge.source not in numbers or edge.target not in numbers:
            continue
        values = tuple(Value(v) if isinstance(v, str) else v for v in edge.values)
        key = (edge.source, edge.target)
        held = found.get(key)
        if held is None:
            found[key] = replace(edge, values=values)
            continue
        found[key] = replace(
            held,
            values=held.values + values,
            line=min(held.line, edge.line, key=_STRENGTH.index),
            uncertain=held.uncertain and edge.uncertain,
            note=" ".join(dict.fromkeys(n for n in (held.note, edge.note) if n)),
            aside=tuple(dict.fromkeys((*held.aside, *edge.aside))),
        )
    return list(found.values())


def _order(cards: Sequence[Card], edges: Sequence[Edge]) -> dict[str, list[str]]:
    """What places each card: a dotted edge counts only between cards nothing else orders."""
    before: dict[str, list[str]] = {card.key: [] for card in cards}
    for edge in sorted(edges, key=lambda e: e.line is LineStyle.DOTTED):
        if edge.line is LineStyle.DOTTED and (
            _follows(before, edge.target, edge.source) or _follows(before, edge.source, edge.target)
        ):
            continue
        before[edge.target].append(edge.source)
    return before


def _follows(before: dict[str, list[str]], card: str, other: str) -> bool:
    pending, seen = [card], set()
    while pending:
        for found in before[pending.pop()]:
            if found == other:
                return True
            if found not in seen:
                seen.add(found)
                pending.append(found)
    return False


def _depths(before: dict[str, list[str]]) -> dict[str, int]:
    depth: dict[str, int] = {}
    started: set[str] = set()
    for root in before:
        if root in started:
            continue
        started.add(root)
        stack = [(root, iter(before[root]))]
        while stack:
            key, pending = stack[-1]
            for other in pending:
                if other not in started:
                    started.add(other)
                    stack.append((other, iter(before[other])))
                    break
            else:
                done = [depth[other] for other in before[key] if other in depth]
                depth[key] = 1 + max(done) if done else 0
                stack.pop()
    return depth


def _value_parts(values: Sequence[Value]) -> tuple[Part, ...]:
    if all(v.kind == VALUE and not v.href and not v.note for v in values):
        return (Part(", ".join(v.text for v in values)),)
    return tuple(
        part
        for value in values
        for part in (
            Part(value.text, value.href, icon=value.kind.icon),
            *((Part(f"({value.note})"),) if value.note else ()),
        )
    )


def fill(words: str, **names: str) -> str:
    """Put names where `words` has `{card}` and the like, in one pass, so no name is read again."""
    return re.sub(r"\{(\w+)\}", lambda found: names.get(found[1], found[0]), words)


def _links(
    card: Card,
    edges: Sequence[Edge],
    flow: Flow,
    numbers: dict[str, int],
    depth: dict[str, int],
) -> tuple[tuple[Detail, ...], tuple[Detail, ...], tuple[Detail, ...]]:
    """What a card comes after, what it receives and what it passes on, in words."""
    labels = flow.labels

    def title(other: str) -> str:
        return flow.cards[numbers[other]].title

    def mark(uncertain: bool) -> str:
        return labels.uncertain_mark if uncertain else ""

    def name(edge: Edge) -> str:
        # What only the drawing of the line would otherwise say.
        said = [
            # An uncertain edge that passes nothing has no other line to carry its mark.
            mark(edge.uncertain and not edge.values),
            labels.dashed if edge.line is LineStyle.DASHED else "",
            labels.cycle if depth[edge.source] >= depth[edge.target] else "",
        ]
        words = ", ".join(word for word in said if word)
        return f"{title(edge.source)} ({words})" if words else title(edge.source)

    incoming = [e for e in edges if e.target == card.key]
    needs = [name(e) for e in incoming if e.line is not LineStyle.DOTTED]
    also = [
        name(e)
        for e in incoming
        if e.line is LineStyle.DOTTED and (not e.values or depth[e.source] >= depth[card.key])
    ]
    first = [
        Detail(label, (Part(", ".join(names)),))
        for label, names in ((labels.needs, needs), (labels.also_after, also))
        if names
    ]
    if card.line and card.line.title:
        first.append(Detail(card.line.text, (Part(card.line.title),)))
    receives = []
    for edge in incoming:
        source = title(edge.source)
        if edge.values:
            label = fill(labels.receives, card=source)
            receives.append(Detail(label, _value_parts(edge.values), mark(edge.uncertain)))
        if edge.note:
            receives.append(Detail(fill(labels.note, card=source), (Part(edge.note),)))
    passes = [
        Detail(
            fill(labels.passes, card=title(e.target)),
            _value_parts(e.values),
            mark(e.uncertain),
        )
        for e in edges
        if e.source == card.key and e.values
    ]
    for port in (p for p in flow.ports if p.card == card.key):
        entering = port.side is PortSide.IN
        label = fill(labels.from_outside if entering else labels.out, kind=port.kind.label)
        note = (Part(f"({port.note})"),) if port.note else ()
        rows = receives if entering else passes
        if port.fact:
            rows.append(port.fact)
            continue
        parts = (Part(port.name, icon=port.kind.icon), *note)
        rows.append(Detail(label, parts, mark(port.uncertain)))
        rows += port.details
    return tuple(first), tuple(receives), tuple(passes)


def _ordered(legend: tuple[LegendItem, ...], order: Sequence[str]) -> tuple[LegendItem, ...]:
    """The entries `order` names, sorted among the places they hold."""
    rank = {label: at for at, label in enumerate(order)}
    named = iter(sorted((i for i in legend if i.label in rank), key=lambda i: rank[i.label]))
    return tuple(next(named) if item.label in rank else item for item in legend)


def _marker(edge: Edge, note_only: str) -> Kind | None:
    if not edge.values:
        return Kind("note", note_only, "note") if edge.note or edge.aside else None
    return next((v.kind for v in edge.values if v.kind.large), edge.values[0].kind)


def _width(cards: Sequence[Card], smallest: int, largest: int, single: int) -> int:
    if len(cards) == 1:
        return single
    longest = max((len(card.title) for card in cards), default=0)
    return max(smallest, min(largest, int(longest * _CHAR_WIDTH + _PADDING)))


def _legend(
    flow: Flow, lines: Sequence[Line], terminals: Sequence[Terminal]
) -> tuple[LegendItem, ...]:
    labels = flow.labels
    swatches = dict.fromkeys(
        LegendItem(LegendKind.SWATCH, line.legend, icon=line.icon or "", style=line.tone or "")
        for line in (card.line for card in flow.cards)
        if line and line.legend
    )
    tags: dict[str, Tag] = {}
    for card in flow.cards:
        for tag in (*card.tags, *(tag for step in card.steps for tag in step.tags)):
            if tag.legend:
                tags.setdefault(tag.legend, tag)
    found = list(swatches)
    found += [
        LegendItem(LegendKind.TAG, tag.legend, tag.sample or tag.text) for tag in tags.values()
    ]
    styles = {line.edge.line for line in lines}
    for style, label in (
        (LineStyle.SOLID, labels.after),
        (LineStyle.DOTTED, labels.dotted),
        (LineStyle.DASHED, labels.dashed),
    ):
        if style in styles:
            found.append(LegendItem(LegendKind.LINE, label, style=style))
    markers = dict.fromkeys(line.marker for line in lines if line.marker)
    found += [LegendItem(LegendKind.VALUE, kind.label, icon=kind.icon) for kind in markers]
    for side, label in ((PortSide.IN, labels.port_in), (PortSide.OUT, labels.port_out)):
        if any(t.side is side for t in terminals):
            found.append(LegendItem(LegendKind.LINE, label, style=LineStyle.DASHED))
    ports = dict.fromkeys(t.kind for t in terminals)
    found += [LegendItem(LegendKind.KIND, kind.label, icon=kind.icon) for kind in ports]
    if any(line.edge.uncertain for line in lines) or any(t.uncertain for t in terminals):
        found.append(LegendItem(LegendKind.UNCERTAIN, labels.uncertain, labels.uncertain_mark))
    return tuple(found)
