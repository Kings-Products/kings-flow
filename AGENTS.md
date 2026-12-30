# yaml2flow

Python library and CLI (`yaml2flow`) that draws a flow of cards, or a map of who relates to whom, as self-contained HTML.
Package `yaml2flow` under `src/`. It never calls a model nor the network.

## Layout

| Module | Role |
|---|---|
| `__init__.py` | The public API (`__all__`) |
| `model.py` | Dataclasses and `StrEnum`s of a flow and of how it is drawn |
| `_layout.py` | Columns by dependency, lines, ports, the words of each card and the legend |
| `_render.py` | `render`, `page`, `stylesheet`, `script` |
| `maps.py` | Dataclasses and `StrEnum` of a map and of how it is drawn |
| `_map_layout.py` | Heights and places of the boxes of a map and the paths of its lines |
| `_map_render.py` | `render_map` |
| `_markup.py` | What flows and maps share to become markup: `Rendered` and the templates |
| `_reader.py` | `read_file` and `read_flow`: the YAML format, its limits and its errors |
| `_yaml.py` | YAML loading that keeps every scalar as text |
| `_links.py` | Which addresses become links |
| `_icons.py` | The built-in icons |
| `cli.py` | The `build` command |
| `templates/`, `static/` | The markup, and the style sheets and scripts that draw on it; `map.*` are those of maps |

A leading underscore marks a module that is not public API. `tests/test_<module>.py` covers
`src/yaml2flow/[_]<module>.py`.

## Design rules

- The package knows nothing of what the cards stand for: no words of any product in it.
- No layout library. Columns are computed in Python; the script draws the lines from the measured
  cards, so the markup is complete and readable without it.
- A map is placed and routed in Python. `static/map.js` repeats that arithmetic when boxes are
  hidden or folds open, so the two stay alike.
- Every text is escaped by the templates. Links are `http(s)`, relative or `#`. The SVG of
  `Flow.icons` and `Map.icons` are the only trusted input, and no file can give it.
- A flow or map file is untrusted: limits, no implicit types, no code. The first problem is an
  error that names the file and the key; the command exits with 2.
- Colours, fonts and sizes are `--yf-*` properties declared with no specificity, so a host page
  overrides them. The sheet styles nothing outside `.yf`, `.yf-list`, `.yf-map` and `.yf-map-list`.
- Output is deterministic.

## Code standards

- Docstrings: Google style, English, on every public module, class, function and method.
- Comments only for a non-obvious why.
- Closed sets are `enum.StrEnum`s, shapes we own are frozen `@dataclass`es.
- Type hints everywhere, one job per function, relative imports inside the package.
- Tests name the behaviour and run Given / When / Then separated by blank lines.

## Documentation

The pages of the site are in the repository's wiki, not here; `_Sidebar.md` of the wiki says which
pages go to the site, their order and names. `docs/` holds the theme and `python -m docs`, which
builds the site from the wiki with Zensical into `build/docs-site` and checks it.

| Module | Role |
|---|---|
| `docs/__main__.py` | Gets the wiki (`DOCS_WIKI`, or a clone of the published one), builds and checks |
| `docs/wiki.py` | The sidebar, the conversion of wiki links and the description of each page |
| `docs/checks.py` | Empty pages, anchors, README links, the pages of the text files, the pointers to them, the CLI option tables of `CLI.md` and the key tables of `Flow-file.md` |
| `docs/theme/main.html` | The line under each title that points an AI to the text of the page |
| `docs/assets/`, `docs/config.yml`, `docs/logo.svg` | Theme, the icon, the logo of the README and the first page, and the screenshots they show |

The site is also published as text ([llms.txt](https://llmstxt.org)) by the `llmstxt` plugin of
Zensical, which `python -m docs` configures from the sidebar: a Markdown copy of each page as
`index.md` beside its HTML, `llms.txt`, `llms-full.txt` and the `describedby` and `alternate` links
of each head.

A new command, option of a command or key of the flow file fails the build until its wiki page lists it. So does a
page with no paragraph under its title: its first sentence describes the page in `llms.txt`. A text
change goes in the wiki branch `pr-<number>` of its pull request.

## Releases

| Workflow | Does |
|---|---|
| `main.yml` | On a push to `main`: tag and GitHub Release (from the PR title), `deploy / pypi`, then the site |
| `site-publish.yml` | Publishes the documentation on GitHub Pages; called by the release, or run by hand from `main` |
| `wiki-sync.yml` | Publishes the wiki branch of a merged PR |

PyPI trusts `main.yml` and the `pypi` environment (trusted publishing, project `yaml2flow`): renaming
either one breaks publishing. `README.md` is also the PyPI page, so its links are absolute.

## Commands

- Install: `pip install -e . ruff`; for the documentation, `pip install -e '.[docs]'`
- Tests: `python -m unittest discover -s tests`
- Lint: `ruff check . && ruff format --check .`
- Documentation site: `DOCS_WIKI=<folder of the wiki> python -m docs`

## Rules

- Everything committed is in English.
- The version comes from git tags (hatch-vcs); never write it in a file.
