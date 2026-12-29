"""Command line entry point of Kings Flow."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from ._reader import FlowError, read_flow
from ._render import page

USAGE_EXIT_CODE = 2
WRITE_ERROR_EXIT_CODE = 1


def build_parser() -> argparse.ArgumentParser:
    """Build the parser with its `build` subcommand."""
    parser = argparse.ArgumentParser(
        prog="kings-flow", description="Draws a flow of cards as a self-contained HTML page."
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subcommands = parser.add_subparsers(dest="command", required=True)
    build = subcommands.add_parser("build", help="write the page of a flow file")
    build.add_argument("file", type=Path, help="YAML file of the flow")
    build.add_argument("-o", "--output", type=Path, required=True, help="HTML file to write")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line and return the exit code."""
    args = build_parser().parse_args(argv)
    try:
        flow = read_flow(args.file)
    except FlowError as error:
        print(f"kings-flow: {error}", file=sys.stderr)
        return USAGE_EXIT_CODE
    if args.output.resolve() == args.file.resolve():
        print("kings-flow: the output would overwrite the flow file", file=sys.stderr)
        return USAGE_EXIT_CODE
    try:
        args.output.write_text(page(flow), encoding="utf-8")
    except OSError as error:
        print(f"kings-flow: {args.output}: {error.strerror}", file=sys.stderr)
        return WRITE_ERROR_EXIT_CODE
    return 0
