"""Command line entry point of yaml2flow."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from ._reader import FlowError, read_file
from ._render import page

USAGE_EXIT_CODE = 2
WRITE_ERROR_EXIT_CODE = 1


def build_parser() -> argparse.ArgumentParser:
    """Build the parser with its `build` subcommand."""
    parser = argparse.ArgumentParser(
        prog="yaml2flow",
        description="Draws a flow of cards, or a map, as a self-contained HTML page.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subcommands = parser.add_subparsers(dest="command", required=True)
    build = subcommands.add_parser("build", help="write the page of a flow or map file")
    build.add_argument("file", type=Path, help="YAML file of the flow or map")
    build.add_argument("-o", "--output", type=Path, required=True, help="HTML file to write")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line and return the exit code."""
    args = build_parser().parse_args(argv)
    try:
        flow = read_file(args.file)
    except FlowError as error:
        print(f"yaml2flow: {error}", file=sys.stderr)
        return USAGE_EXIT_CODE
    if args.output.resolve() == args.file.resolve():
        print("yaml2flow: the output would overwrite the flow file", file=sys.stderr)
        return USAGE_EXIT_CODE
    try:
        args.output.write_text(page(flow), encoding="utf-8")
    except OSError as error:
        print(f"yaml2flow: {args.output}: {error.strerror}", file=sys.stderr)
        return WRITE_ERROR_EXIT_CODE
    return 0
