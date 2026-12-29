# Kings Flow

Python library and CLI (`kings-flow`) that draws a flow of cards as self-contained HTML. Package
`kings_flow` under `src/`. It never calls a model nor the network.

## Layout

| Module | Role |
|---|---|
| `__init__.py` | The public API (`__all__`) |
| `model.py` | Dataclasses and `StrEnum`s of a flow and of how it is drawn |
| `_layout.py` | Columns by dependency, lines, ports, the words of each card and the legend |
| `_render.py` | `render`, `page`, `stylesheet`, `script` |
| `_reader.py` | `read_flow`: the YAML format, its limits and its errors |
| `_yaml.py` | YAML loading that keeps every scalar as text |
| `_links.py` | Which addresses become links |
| `_icons.py` | The built-in icons |
| `cli.py` | The `build` command |
| `templates/`, `static/` | The markup, and the style sheet and script that draw on it |

A leading underscore marks a module that is not public API. `tests/test_<module>.py` covers
`src/kings_flow/[_]<module>.py`.

## Design rules

- The package knows nothing of what the cards stand for: no words of any product in it.
- No layout library. Columns are computed in Python; the script draws the lines from the measured
  cards, so the markup is complete and readable without it.
- Every text is escaped by the templates. Links are `http(s)`, relative or `#`. The SVG of
  `Flow.icons` is the only trusted input, and no file can give it.
- A flow file is untrusted: limits, no implicit types, no code. The first problem is an error that
  names the file and the key; the command exits with 2.
- Colours, fonts and sizes are `--kf-*` properties declared with no specificity, so a host page
  overrides them. The sheet styles nothing outside `.kf` and `.kf-list`.
- Output is deterministic.

## Code standards

- Docstrings: Google style, English, on every public module, class, function and method.
- Comments only for a non-obvious why.
- Closed sets are `enum.StrEnum`s, shapes we own are frozen `@dataclass`es.
- Type hints everywhere, one job per function, relative imports inside the package.
- Tests name the behaviour and run Given / When / Then separated by blank lines.

## Commands

- Install: `pip install -e . ruff`
- Tests: `python -m unittest discover -s tests`
- Lint: `ruff check . && ruff format --check .`

## Rules

- Everything committed is in English.
- The version comes from git tags (hatch-vcs); never write it in a file.
