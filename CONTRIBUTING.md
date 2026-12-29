# Contributing

## From an idea to a merge

| Step | What to do |
|---|---|
| 1. Issue | [Open one](https://github.com/Kings-Products/kings-flow/issues/new) and wait for a maintainer to agree before writing code. A typo or another small fix can go straight to a pull request |
| 2. Fork | Fork the repository and work in a branch of your fork: only maintainers push here |
| 3. Pull request | Open it from your fork into `main`, with `Fixes #<issue>` in the text |
| 4. Review | A maintainer reviews it and merges it |

A security problem never goes in an issue: see [SECURITY.md](./SECURITY.md).

## Set up

Python 3.11 or newer and git.

```bash
git clone https://github.com/Kings-Products/kings-flow
cd kings-flow
python3 -m venv .venv && . .venv/bin/activate
pip install -e . ruff==0.17.7
```

## Test

The tests use `unittest` from the standard library. The browser tests run in headless Chrome; they
are skipped when Chrome is missing (set `CHROME` to its path), except in CI, where that is a failure.

```bash
python -m unittest discover -s tests
```

## Lint

```bash
ruff check . && ruff format --check .
```

## Code standards

| Topic | Rule |
|---|---|
| Language | Everything committed is in English |
| Docstrings | Google style on public modules, classes and functions; `ruff` checks it outside `tests/` |
| Comments | Only for a non-obvious why |
| Tests | `tests/` mirrors `src/`; Given / When / Then, one behaviour per test |

The layout and the design rules are in [AGENTS.md](./AGENTS.md).

## Documentation

The pages of the site are in the
[wiki](https://github.com/Kings-Products/kings-flow/wiki), not in this repository. `_Sidebar.md`
of the wiki says which pages go to the site, their order, sections and names. `docs/` holds the theme
and the program that builds the site from the wiki with Zensical.

| To change | Do |
|---|---|
| A text | Commit it in the wiki branch `pr-<number>` of your pull request, never in `master`; merging the pull request publishes it into the wiki |
| The theme or the build | Edit `docs/` in the pull request |

Each fact lives on one page: link to it instead of repeating it. Link to another page by its wiki
name, without `.md` and without a link title, plus `#heading` for a section. Images need an `https://`
address.

```bash
pip install -e '.[docs]'
git clone https://github.com/Kings-Products/kings-flow.wiki.git ../kings-flow.wiki

# The wiki branch of your pull request
git -C ../kings-flow.wiki switch -c pr-<number>

# Build into build/docs-site with the pages of that folder; without DOCS_WIKI, the published wiki
DOCS_WIKI=../kings-flow.wiki python -m docs

# Look at it at http://localhost:8000
python -m http.server -d build/docs-site

# Commit the text in the wiki folder, then
git -C ../kings-flow.wiki push -u origin pr-<number>
```

From a fork you cannot push to the wiki: put the text in the pull request description. A maintainer
creates the branch, and merges it into the wiki by hand after the merge, because the automatic sync
cannot write from a fork.

The build also checks the links, the CLI options and the keys of the flow file against the code. The
wiki has a single published version, so when a merge into an `epic/**` branch publishes a new option,
the `Docs` job of a pull request into `main` and the site build from `main` fail until the epic is
merged.

The site is published by each release. To publish a text or site fix without one, run the
`site-publish` workflow from `main` (Actions tab, or `gh workflow run site-publish.yml`).

## Releases

Merging into `main` releases, with the type taken from the pull request title: CI creates the tag and
a GitHub Release with the built wheel and sdist, publishes them on PyPI and publishes the documentation
site. `[NONE]` releases nothing. The version comes from the git tag, so no file holds it.
