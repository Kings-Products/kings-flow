"""Loads YAML that may come from anyone: every scalar stays the text the file writes."""

from typing import Any, ClassVar

import yaml

_BaseLoader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
_MAX_DEPTH = 50


class ParseError(Exception):
    """A text that cannot be used; the message says why."""


class _TextLoader(_BaseLoader):
    """A safe loader with no implicit types, so no value is rewritten and no `<<` merges."""

    yaml_implicit_resolvers: ClassVar = {}


# An explicit `!!int` would still build a number, which can be too long to write back as text.
for _tag in ("bool", "int", "float"):
    _TextLoader.add_constructor(f"tag:yaml.org,2002:{_tag}", _BaseLoader.construct_scalar)


def load_yaml(text: str) -> Any:
    """Parse one YAML document.

    Raises:
        ParseError: It is not valid YAML, is nested too deeply or writes a key twice.
    """
    try:
        _check_depth(text)
        repeated = _repeated_key(text)
        if repeated is not None:
            raise ParseError(f"the key {repeated!r} is written twice")
        return yaml.load(text, Loader=_TextLoader)
    except yaml.YAMLError as error:
        lines = str(error).strip().splitlines()
        where = getattr(error, "problem_mark", None)
        at = f" (line {where.line + 1})" if where else ""
        raise ParseError(f"invalid YAML: {lines[0] if lines else 'error'}{at}") from error
    except (RecursionError, ValueError, AttributeError, IndexError, KeyError, TypeError) as error:
        raise ParseError(f"unreadable: {type(error).__name__}") from error


def _check_depth(text: str) -> None:
    """Refuse deep nesting before building it, which could overflow the C stack."""
    loader = _TextLoader(text)
    depth = 0
    try:
        while loader.check_event():
            event = loader.get_event()
            if isinstance(event, yaml.CollectionStartEvent):
                depth += 1
                if depth > _MAX_DEPTH:
                    raise ParseError("nested too deeply")
            elif isinstance(event, yaml.CollectionEndEvent):
                depth -= 1
    finally:
        loader.dispose()


def _repeated_key(text: str) -> str | None:
    pending = [yaml.compose(text, Loader=_TextLoader)]
    seen: set[int] = set()
    while pending:
        node = pending.pop()
        # An alias is the same node again: looking at each once keeps the walk as long as the file.
        if id(node) in seen:
            continue
        seen.add(id(node))
        if isinstance(node, yaml.MappingNode):
            keys: set[str] = set()
            for key, value in node.value:
                pending.append(value)
                if isinstance(key, yaml.ScalarNode):
                    if key.value in keys:
                        return key.value
                    keys.add(key.value)
        elif isinstance(node, yaml.SequenceNode):
            pending.extend(node.value)
    return None
