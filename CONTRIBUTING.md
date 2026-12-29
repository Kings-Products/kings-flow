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
