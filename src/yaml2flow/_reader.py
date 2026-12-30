"""Reads a flow or map file.

The file is untrusted. Only the keys of the format are followed, each up to a limit, and the text
kept of one file has a limit of its own, which an alias counts against each time it is used. The
first thing that cannot be used ends the reading with an error that names the file and the key.
"""

import stat
from collections.abc import Callable
from dataclasses import fields
from enum import StrEnum
from pathlib import Path
from typing import Any, NoReturn, TypeVar

from ._icons import ICONS
from ._layout import fill
from ._links import safe_href
from ._yaml import ParseError, load_yaml
from .maps import Map, MapColumn, MapItem, MapLabels, MapLink, Strength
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
    Part,
    Port,
    PortSide,
    Step,
    Tag,
    Tone,
    Value,
)

MAX_FILE_BYTES = 200_000
MAX_CARDS = 40
MAX_STEPS = 40
MAX_ENTRIES = 20
"""Entries of one list or mapping, cards and steps apart."""
MAX_TEXT = 1000
MAX_NAME = 120
MAX_KEPT = MAX_FILE_BYTES
"""Characters of all the texts kept of one file."""
MAX_COLUMNS = 6
"""Columns of a map."""
MAX_COLUMN_ITEMS = 60
MAX_LINKS = 250
"""Links of a map, weak ones included."""

_NOTHING = ("", "~", "null", "Null", "NULL")
_TRUE = ("true", "True", "TRUE")
_FALSE = ("false", "False", "FALSE")

_TOP_KEYS = ("name", "description", "group", "trigger", "cards", "map", "kinds", "labels")
_MAP_TOP_KEYS = ("name", "description", "group", "map", "labels")
_MAP_LABEL_KEYS = tuple(field.name for field in fields(MapLabels))
_COLUMN_KEYS = ("name", "href", "items")
_ITEM_KEYS = ("name", "description", "note", "href", "icon", "tone", "calls", "mentions")
_STRENGTHS = {"calls": Strength.STRONG, "mentions": Strength.WEAK}
_CARD_KEYS = (
    "name",
    "description",
    "note",
    "needs",
    "passes",
    "optional",
    "when",
    "waits",
    "steps",
    "line",
    "tags",
    "href",
    "open",
    "enters",
    "leaves",
)
_OPTIONAL_KEYS = ("reason", "default")
_STEP_KEYS = ("name", "uses", "note", "waits", "href", "tags")
_NEED_KEYS = ("card", "line", "uncertain", "note")
_VALUE_KEYS = ("text", "kind", "href", "note")
_PORT_KEYS = ("name", "kind", "uncertain", "note", "details")
_LINE_KEYS = ("text", "icon", "tone", "title", "legend")
_TAG_KEYS = ("text", "legend", "title", "expands", "sample")
_KIND_KEYS = ("label", "icon", "large", "word")
# The labels a file may set; the others are for callers of the package.
_LABEL_KEYS = (
    "after",
    "dotted",
    "dashed",
    "port_in",
    "port_out",
    "uncertain_mark",
    "uncertain",
    "note_only",
    "needs",
    "also_after",
    "cycle",
    "receives",
    "passes",
    "note",
    "from_outside",
    "out",
    "receives_block",
    "passes_block",
    "passing",
    "may_pass",
    "name",
    "used_by",
    "leaves_from",
)

_Choice = TypeVar("_Choice", bound=StrEnum)
_Entry = TypeVar("_Entry")


class FlowError(Exception):
    """A flow file that cannot be used; the message names the file and the key."""


def read_flow(path: str | Path) -> Flow:
    """Read a YAML flow file, one with `cards`.

    Args:
        path: The file, at most `MAX_FILE_BYTES` long.

    Raises:
        FlowError: The file cannot be read, does not follow the format or holds a map.
    """
    found = read_file(path)
    if isinstance(found, Map):
        _File(Path(path)).fail("map", "this file holds a map, not cards: read it with read_file")
    return found


def read_file(path: str | Path) -> Flow | Map:
    """Read a YAML file that holds `cards`, a flow, or `map`, a map.

    Args:
        path: The file, at most `MAX_FILE_BYTES` long.

    Raises:
        FlowError: The file cannot be read or does not follow the format.
    """
    return _File(Path(path)).read()


class _File:
    """Reads one file; every error names it."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.kept = 0
        self.value_kinds = {"value": VALUE, "file": FILE}
        self.port_kinds = {
            "value": PORT_VALUE,
            "file": Kind("file", "File", "file"),
        }

    def fail(self, where: str, reason: str) -> NoReturn:
        said = f"{self.path}: {where}: {reason}" if where else f"{self.path}: {reason}"
        # Keys and paths come from outside: none may move the cursor of who reads the message.
        raise FlowError("".join(c if c.isprintable() else repr(c)[1:-1] for c in said))

    def read(self) -> Flow | Map:
        data = self._load()
        if "map" in data:
            if "cards" in data:
                self.fail("map", "a file has cards or a map, not both")
            return self._map(data)
        self._known(data, _TOP_KEYS, "")
        self._kinds(data.get("kinds"))
        entries = data.get("cards")
        if not isinstance(entries, dict) or not entries:
            self.fail("cards", "required: a mapping of id to card, unless the file has a map")
        if len(entries) > MAX_CARDS:
            self.fail("cards", f"more than {MAX_CARDS} cards")
        cards, edges, ports = [], [], []
        raw: dict[str, dict[Any, Any]] = {}
        for key, value in entries.items():
            ident = self._name(key, "cards")
            if not ident or ident in raw:
                self.fail("cards", f"missing or repeated card id {key!r}")
            raw[ident] = self._mapping(value, _CARD_KEYS, f"cards.{ident}")
        needs = {ident: self._needs(ident, raw) for ident in raw}
        self._check_cycles(needs)
        passes = {ident: self._passes(ident, raw, needs) for ident in raw}
        for ident, card in raw.items():
            where = f"cards.{ident}"
            cards.append(self._card(ident, card, where))
            for source, (line, uncertain, note) in needs[ident].items():
                values = passes[source].get(ident, ())
                edges.append(Edge(source, ident, values, line, uncertain, note))
            ports += self._ports(ident, card.get("enters"), PortSide.IN, f"{where}.enters")
            ports += self._ports(ident, card.get("leaves"), PortSide.OUT, f"{where}.leaves")
        trigger = self._list(data.get("trigger"), "trigger", self._required)
        # `group` belongs to whoever lists several files; it is checked and not drawn.
        self._text(data.get("group"), "group")
        return Flow(
            cards=tuple(cards),
            edges=tuple(edges),
            ports=tuple(ports),
            name=self._name(data.get("name"), "name") or self.path.stem,
            description=self._text(data.get("description"), "description") or "",
            trigger=trigger,
            labels=self._labels(data.get("labels")),
        )

    def _map(self, data: dict[Any, Any]) -> Map:
        self._known(data, _MAP_TOP_KEYS, "")
        entries = data.get("map")
        if not isinstance(entries, dict) or not entries:
            self.fail("map", "required: a mapping of id to column")
        if len(entries) > MAX_COLUMNS:
            self.fail("map", f"more than {MAX_COLUMNS} columns")
        columns: dict[str, tuple[str, str | None]] = {}
        raw: dict[str, tuple[str, dict[Any, Any]]] = {}
        for key, value in entries.items():
            ident = self._name(key, "map")
            if not ident or ident in columns:
                self.fail("map", f"missing or repeated column id {key!r}")
            where = f"map.{ident}"
            column = self._mapping(value, _COLUMN_KEYS, where)
            columns[ident] = (
                self._name(column.get("name"), f"{where}.name") or ident,
                self._href(column.get("href"), f"{where}.href"),
            )
            self._map_items(ident, column.get("items"), raw)
        if not raw:
            self.fail("map", "no column has an item")
        labels = MapLabels(**self._words(data.get("labels"), _MAP_LABEL_KEYS))
        items: dict[str, list[MapItem]] = {ident: [] for ident in columns}
        links: list[MapLink] = []
        titles: dict[str, str] = {}
        for ident, (column, item) in raw.items():
            where = f"map.{column}.items.{ident}"
            items[column].append(self._map_item(ident, item, where))
            titles[ident] = items[column][-1].title
        for ident, (column, item) in raw.items():
            where = f"map.{column}.items.{ident}"
            for key, strength in _STRENGTHS.items():
                at = f"{where}.{key}"
                links += self._map_links(ident, item.get(key), strength, titles, labels, at)
                if len(links) > MAX_LINKS:
                    self.fail("map", f"more than {MAX_LINKS} links")
        self._text(data.get("group"), "group")
        return Map(
            columns=tuple(
                MapColumn(ident, title, tuple(items[ident]), href)
                for ident, (title, href) in columns.items()
            ),
            links=tuple(links),
            name=self._name(data.get("name"), "name") or self.path.stem,
            description=self._text(data.get("description"), "description") or "",
            labels=labels,
        )

    def _map_items(
        self, column: str, value: Any, raw: dict[str, tuple[str, dict[Any, Any]]]
    ) -> None:
        """Add the items of a column to `raw`, the items of all columns by key."""
        where = f"map.{column}.items"
        if _absent(value):
            return
        if not isinstance(value, dict):
            self.fail(where, "must be a mapping of id to item")
        if len(value) > MAX_COLUMN_ITEMS:
            self.fail(where, f"more than {MAX_COLUMN_ITEMS} items")
        for key, item in value.items():
            ident = self._name(key, where)
            if not ident:
                self.fail(where, f"missing item id {key!r}")
            if ident in raw:
                other = raw[ident][0]
                self.fail(f"{where}.{ident}", f"repeated key, already in column {other!r}")
            raw[ident] = column, self._mapping(item, _ITEM_KEYS, f"{where}.{ident}")

    def _map_item(self, ident: str, data: dict[Any, Any], where: str) -> MapItem:
        return MapItem(
            key=ident,
            title=self._name(data.get("name"), f"{where}.name") or ident,
            tooltip=self._text(data.get("description"), f"{where}.description") or "",
            note=self._text(data.get("note"), f"{where}.note") or "",
            href=self._href(data.get("href"), f"{where}.href"),
            icon=self._icon(data.get("icon"), f"{where}.icon"),
            tone=self._choice(data.get("tone"), Tone, f"{where}.tone"),
        )

    def _map_links(
        self,
        source: str,
        value: Any,
        strength: Strength,
        titles: dict[str, str],
        labels: MapLabels,
        where: str,
    ) -> tuple[MapLink, ...]:
        found: set[str] = set()

        def one(entry: Any, at: str) -> MapLink:
            target = self._required(entry, at)
            if target not in titles:
                self.fail(at, f"{target!r} is not an item")
            if target == source:
                self.fail(at, "an item cannot link to itself")
            if target in found:
                self.fail(at, f"{target!r} is listed twice")
            found.add(target)
            # Each link says both titles in its label, as often as the words of the file do.
            words = labels.strong if strength == Strength.STRONG else labels.weak
            label = fill(words, source=titles[source], target=titles[target])
            self._keep(len(fill(labels.opens, label=label)), at)
            return MapLink(source, target, strength)

        return self._list(value, where, one)

    def _load(self) -> dict[Any, Any]:
        try:
            found = self.path.stat()
            if not stat.S_ISREG(found.st_mode):
                self.fail("", "not a regular file")
            if found.st_size > MAX_FILE_BYTES:
                self.fail("", f"larger than {MAX_FILE_BYTES} bytes")
            data = load_yaml(self.path.read_bytes().decode("utf-8-sig"))
        except OSError as error:
            self.fail("", error.strerror or type(error).__name__)
        except UnicodeDecodeError:
            self.fail("", "not UTF-8 text")
        except ParseError as error:
            self.fail("", str(error))
        if not isinstance(data, dict):
            self.fail("", "not a YAML mapping")
        return data

    def _kinds(self, value: Any) -> None:
        for key, entry in self._mapping(value, None, "kinds").items():
            ident = self._name(key, "kinds") or self.fail("kinds", "a kind has no id")
            where = f"kinds.{ident}"
            entry = self._mapping(entry, _KIND_KEYS, where)
            kind = Kind(
                ident,
                self._name(entry.get("label"), f"{where}.label")
                or self.fail(f"{where}.label", "required"),
                self._icon(entry.get("icon"), f"{where}.icon") or "value",
                self._flag(entry.get("large"), f"{where}.large") or False,
                self._name(entry.get("word"), f"{where}.word") or "",
            )
            self.value_kinds[ident] = self.port_kinds[ident] = kind

    def _labels(self, value: Any) -> Labels:
        return Labels(**self._words(value, _LABEL_KEYS))

    def _words(self, value: Any, keys: tuple[str, ...]) -> dict[str, str]:
        """The `labels` of the file, of those the format allows."""
        words = {}
        for key, word in self._mapping(value, keys, "labels").items():
            where = f"labels.{key}"
            words[key] = self._name(word, where) or self.fail(where, "required")
        return words

    def _needs(self, ident: str, raw: dict[str, Any]) -> dict[str, tuple[LineStyle, bool, str]]:
        where = f"cards.{ident}.needs"
        found: dict[str, tuple[LineStyle, bool, str]] = {}

        def one(entry: Any, at: str) -> None:
            data = entry if isinstance(entry, dict) else {"card": entry}
            self._known(data, _NEED_KEYS, at)
            other = self._name(data.get("card"), f"{at}.card" if data is entry else at)
            if other not in raw:
                self.fail(at, f"{other!r} is not a card")
            if other in found:
                self.fail(at, f"{other!r} is listed twice")
            line = self._choice(data.get("line"), LineStyle, f"{at}.line") or LineStyle.SOLID
            uncertain = self._flag(data.get("uncertain"), f"{at}.uncertain") or False
            found[other] = (line, uncertain, self._text(data.get("note"), f"{at}.note") or "")

        self._list(raw[ident].get("needs"), where, one)
        return found

    def _check_cycles(self, needs: dict[str, dict[str, Any]]) -> None:
        done: set[str] = set()
        for root in needs:
            if root in done:
                continue
            path = [root]
            stack = [iter(needs[root])]
            while stack:
                other = next(stack[-1], None)
                if other is None:
                    stack.pop()
                    done.add(path.pop())
                elif other in path:
                    cycle = " -> ".join([*path[path.index(other) :], other])
                    self.fail(f"cards.{path[-1]}.needs", f"makes a cycle: {cycle}")
                elif other not in done:
                    path.append(other)
                    stack.append(iter(needs[other]))

    def _passes(
        self, ident: str, raw: dict[str, Any], needs: dict[str, dict[str, Any]]
    ) -> dict[str, tuple[Value, ...]]:
        """What the card hands on, by the id of the card that receives it."""
        value = raw[ident].get("passes")
        where = f"cards.{ident}.passes"
        if _absent(value):
            return {}
        dependents = [other for other, found in needs.items() if ident in found]
        by_card = isinstance(value, dict) and set(value) <= set(dependents)
        one_value = (
            isinstance(value, dict)
            and "text" in value
            # With no card called `text`, another key is a mistake in the value, named as such.
            and (set(value) <= set(_VALUE_KEYS) or "text" not in dependents)
            and all(isinstance(v, str | None) for v in value.values())
        )
        if by_card and one_value:
            self.fail(
                where,
                "reads both as one value and as values by card, because cards are named like "
                "value keys: put the value, or the values of each card, in a list",
            )
        if isinstance(value, dict) and not one_value:
            found = {}
            for key, passed in value.items():
                if key not in dependents:
                    self.fail(where, f"{str(key)[:80]!r} is not a card that needs this one")
                found[key] = self._list(passed, f"{where}.{key}", self._value)
            return found
        values = self._list(value, where, self._value)
        if not dependents:
            self.fail(where, "no card needs this one")
        # Each dependent is drawn with its own copy of the text.
        size = sum(len(v.text) + len(v.note) + len(v.href or "") + len(v.kind.word) for v in values)
        self._keep(size * (len(dependents) - 1), where)
        return dict.fromkeys(dependents, values)

    def _value(self, entry: Any, where: str) -> Value:
        data = entry if isinstance(entry, dict) else {"text": entry}
        self._known(data, _VALUE_KEYS, where)
        return Value(
            self._required(data.get("text"), f"{where}.text"),
            self._kind(data.get("kind"), self.value_kinds, f"{where}.kind"),
            self._href(data.get("href"), f"{where}.href"),
            self._text(data.get("note"), f"{where}.note") or "",
        )

    def _ports(self, card: str, value: Any, side: PortSide, where: str) -> tuple[Port, ...]:
        def one(entry: Any, at: str) -> Port:
            data = entry if isinstance(entry, dict) else {"name": entry}
            self._known(data, _PORT_KEYS, at)
            details = self._mapping(data.get("details"), None, f"{at}.details")
            return Port(
                card,
                side,
                self._required(data.get("name"), f"{at}.name"),
                self._kind(data.get("kind"), self.port_kinds, f"{at}.kind"),
                self._flag(data.get("uncertain"), f"{at}.uncertain") or False,
                tuple(self._port_detail(k, v, f"{at}.details") for k, v in details.items()),
                self._text(data.get("note"), f"{at}.note") or "",
            )

        return self._list(value, where, one)

    def _port_detail(self, key: Any, value: Any, where: str) -> Detail:
        label = self._name(key, where) or self.fail(where, "a detail has no name")
        return Detail(label, (Part(self._required(value, f"{where}.{label}")),))

    def _card(self, ident: str, data: dict[Any, Any], where: str) -> Card:
        tags, details = [], []
        option = data.get("optional")
        if not _absent(option) and not _says(option, _FALSE):
            if _says(option, _TRUE):
                option = {}
            elif not isinstance(option, dict):
                option = {"reason": option}
            self._known(option, _OPTIONAL_KEYS, f"{where}.optional")
            reason = self._text(option.get("reason"), f"{where}.optional.reason")
            # `null` and `~` are values here, shown like any other.
            default = option.get("default")
            default = (
                None
                if default is None
                else self._text(default, f"{where}.optional.default", written=True)
            )
            tags.append(Tag("optional", "optional", reason or ""))
            if reason:
                details.append(Detail("Optional", (Part(reason),)))
            if default is not None:
                details.append(Detail("Default", (Part(default, code=True),)))
        when = self._text(data.get("when"), f"{where}.when")
        if when:
            tags.append(Tag("if", "has a condition", when))
            details.append(Detail("When", (Part(when),)))
        note = self._text(data.get("note"), f"{where}.note")
        if note:
            details.append(Detail("Note", (Part(note),)))
        steps = self._steps(data.get("steps"), f"{where}.steps")
        waits = self._waits(data.get("waits"), f"{where}.waits")
        if waits is not None or any(t.text == "waits" for step in steps for t in step.tags):
            tags.append(Tag("waits", "waits for you", waits or ""))
        if waits is not None:
            details.append(Detail("Waits for you", (Part(waits),) if waits else ()))
        tags += self._tags(data.get("tags"), f"{where}.tags")
        href = self._href(data.get("href"), f"{where}.href")
        if href and steps:
            self.fail(f"{where}.href", "only a card without steps can be a link")
        return Card(
            key=ident,
            title=self._name(data.get("name"), f"{where}.name") or ident,
            description=self._text(data.get("description"), f"{where}.description"),
            tags=tuple(tags),
            details=tuple(details),
            steps=steps,
            line=self._head_line(data.get("line"), f"{where}.line"),
            href=href,
            open=self._flag(data.get("open"), f"{where}.open"),
        )

    def _steps(self, value: Any, where: str) -> tuple[Step, ...]:
        if _absent(value):
            return ()
        if not isinstance(value, list):
            self.fail(where, "must be a list")
        if len(value) > MAX_STEPS:
            self.fail(where, f"more than {MAX_STEPS} steps")
        return tuple(self._step(entry, f"{where}[{n}]") for n, entry in enumerate(value, 1))

    def _step(self, entry: Any, where: str) -> Step:
        if not isinstance(entry, dict):
            return Step(self._required(entry, where))
        self._known(entry, _STEP_KEYS, where)
        uses = self._text(entry.get("uses"), f"{where}.uses")
        note = self._text(entry.get("note"), f"{where}.note")
        waits = self._waits(entry.get("waits"), f"{where}.waits")
        tags, details = [], []
        if note:
            details.append(Detail("", (Part(note),)))
        if waits is not None:
            tags.append(Tag("waits", "waits for you", waits))
            details.append(Detail("Waits for you", (Part(waits),) if waits else ()))
        tags += self._tags(entry.get("tags"), f"{where}.tags")
        return Step(
            text=self._required(entry.get("name"), f"{where}.name"),
            uses=Part(uses, code=True) if uses else None,
            tags=tuple(tags),
            details=tuple(details),
            href=self._href(entry.get("href"), f"{where}.href"),
        )

    def _tags(self, value: Any, where: str) -> tuple[Tag, ...]:
        def one(entry: Any, at: str) -> Tag:
            data = entry if isinstance(entry, dict) else {"text": entry}
            self._known(data, _TAG_KEYS, at)
            return Tag(
                self._required(data.get("text"), f"{at}.text"),
                self._text(data.get("legend"), f"{at}.legend") or "",
                self._text(data.get("title"), f"{at}.title") or "",
                self._flag(data.get("expands"), f"{at}.expands") or False,
                self._text(data.get("sample"), f"{at}.sample") or "",
            )

        return self._list(value, where, one)

    def _head_line(self, value: Any, where: str) -> HeadLine | None:
        if _absent(value):
            return None
        data = value if isinstance(value, dict) else {"text": value}
        self._known(data, _LINE_KEYS, where)
        return HeadLine(
            self._required(data.get("text"), f"{where}.text"),
            self._icon(data.get("icon"), f"{where}.icon"),
            self._choice(data.get("tone"), Tone, f"{where}.tone"),
            self._text(data.get("title"), f"{where}.title") or "",
            self._text(data.get("legend"), f"{where}.legend") or "",
        )

    def _mapping(self, value: Any, keys: tuple[str, ...] | None, where: str) -> dict[Any, Any]:
        if _absent(value):
            return {}
        if not isinstance(value, dict):
            self.fail(where, "must be a mapping")
        if keys is not None:
            self._known(value, keys, where)
        elif len(value) > MAX_ENTRIES:
            self.fail(where, f"more than {MAX_ENTRIES} entries")
        return value

    def _known(self, data: dict[Any, Any], keys: tuple[str, ...], where: str) -> None:
        for key in data:
            if key not in keys:
                self.fail(where, f"unknown key {str(key)[:80]!r}")

    def _list(
        self, value: Any, where: str, read: Callable[[Any, str], _Entry]
    ) -> tuple[_Entry, ...]:
        """One entry or a list of entries, each read by `read`."""
        if _absent(value):
            return ()
        entries = value if isinstance(value, list) else [value]
        if len(entries) > MAX_ENTRIES:
            self.fail(where, f"more than {MAX_ENTRIES} entries")
        if not isinstance(value, list):
            return (read(value, where),)
        return tuple(read(entry, f"{where}[{n}]") for n, entry in enumerate(entries, 1))

    def _scalar(self, value: Any, where: str, limit: int, written: bool = False) -> str | None:
        if isinstance(value, str) and "\0" in value:
            self.fail(where, "holds a NUL character")
        if value is None or (not written and _absent(value)):
            return None
        if not isinstance(value, str):
            self.fail(where, "is not a text")
        text = value.strip().encode("utf-8", "replace").decode("utf-8")
        if len(text) > limit:
            self.fail(where, f"longer than {limit} characters")
        self._keep(len(text), where)
        return text or None

    def _keep(self, size: int, where: str) -> None:
        self.kept += size
        if self.kept > MAX_KEPT:
            self.fail(
                where,
                f"more than {MAX_KEPT} characters of text, counting each alias use and each card "
                "a value reaches",
            )

    def _name(self, value: Any, where: str) -> str | None:
        return self._scalar(value, where, MAX_NAME)

    def _text(self, value: Any, where: str, written: bool = False) -> str | None:
        return self._scalar(value, where, MAX_TEXT, written)

    def _required(self, value: Any, where: str) -> str:
        return self._text(value, where) or self.fail(where, "required")

    def _flag(self, value: Any, where: str) -> bool | None:
        if _absent(value):
            return None
        if _says(value, _TRUE):
            return True
        if _says(value, _FALSE):
            return False
        self.fail(where, "must be true or false")

    def _waits(self, value: Any, where: str) -> str | None:
        if _absent(value) or _says(value, _FALSE):
            return None
        return "" if _says(value, _TRUE) else self._text(value, where)

    def _choice(self, value: Any, choices: type[_Choice], where: str) -> _Choice | None:
        text = self._text(value, where)
        if text is None:
            return None
        if text not in list(choices):
            self.fail(where, f"must be one of: {', '.join(choices)}")
        return choices(text)

    def _kind(self, value: Any, kinds: dict[str, Kind], where: str) -> Kind:
        text = self._text(value, where) or "value"
        if text not in kinds:
            self.fail(where, f"must be one of: {', '.join(kinds)}")
        return kinds[text]

    def _icon(self, value: Any, where: str) -> str | None:
        text = self._text(value, where)
        if text is not None and text not in ICONS:
            self.fail(where, f"must be one of: {', '.join(ICONS)}")
        return text

    def _href(self, value: Any, where: str) -> str | None:
        text = self._text(value, where)
        if text is not None and safe_href(text) is None:
            self.fail(where, "must be an http(s), relative or # address")
        return text


def _absent(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() in _NOTHING)


def _says(value: Any, words: tuple[str, ...]) -> bool:
    return isinstance(value, str) and value.strip() in words
