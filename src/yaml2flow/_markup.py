"""What the drawing of a flow and that of a map share to become markup."""

import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from markupsafe import Markup

from ._links import safe_href

HERE = Path(__file__).parent
PLAIN_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")


@dataclass(frozen=True, slots=True)
class Rendered:
    """The markup of one flow or map; both are safe to insert into a template as they are."""

    drawing: Markup
    listing: Markup
    """The same content as a plain list, complete without the script."""


def check_names(*names: str) -> None:
    """Refuse a name that could not be written as it is in an id or a class.

    Raises:
        ValueError: A name is not a plain name.
    """
    for name in names:
        if not PLAIN_NAME.fullmatch(name):
            raise ValueError(f"not a plain name: {name!r}")


@cache
def environment() -> Environment:
    """The templates of the package, which escape every text."""
    found = Environment(
        loader=FileSystemLoader(HERE / "templates"),
        autoescape=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    found.filters["safe_href"] = safe_href
    return found
