# Kings Flow

A Python library and command line that draws a flow of cards as self-contained HTML: cards in
columns by what they need, numbered steps, and lines that say what is passed on.

Early version: the API and the file format may still change.

## Quick start

```bash
git clone https://github.com/Kings-Products/kings-flow
cd kings-flow
pip install .
kings-flow build examples/morning-brief.yml -o flow.html
```

The page opens from disk and loads nothing from the network.

## Example

```yaml
name: Orders of the day
cards:
  read:
    name: Read
    passes:
      pack: orders to pack
    steps:
      - name: Read the queue
        uses: orders.py
  pack:
    name: Pack
    needs: [read]
    when: there are orders to pack
    steps:
      - name: Print the labels
        waits: you check the address
```

[examples/build-and-release.yml](examples/build-and-release.yml) shows head lines, kinds, tags,
entries and exits, and a dotted and an uncertain line;
[examples/morning-brief.yml](examples/morning-brief.yml) shows `when`, `optional` and `waits`.

## From Python

```python
from kings_flow import Card, Edge, Flow, render, script, stylesheet

flow = Flow(cards=(Card("a", "Read"), Card("b", "Pack")), edges=(Edge("a", "b", ("orders",)),))
rendered = render(flow, prefix="orders")
page = (
    f"<style>{stylesheet()}</style>{rendered.drawing}{rendered.listing}<script>{script()}</script>"
)
```

Every colour, font and size is a `--kf-*` custom property, for light and dark.

Cards stack into one column when the drawing's container, not the window, is 720px wide or less.
There the legend drops its line and marker entries and the expand button keeps its own width;
`--kf-narrow-drawn: inline-flex` keeps the entries and `--kf-narrow-btn: 100%` widens the button.

`Options` also takes `expand_all=False` (no expand button), `blocks=True` (the facts of a card
grouped into what it receives and passes on), `own_lanes=True` (a lane for each line that skips a
column) and `flip_popover=True`. `Labels` holds the words of the legend, the cards and the popovers.

## License

[Apache-2.0](LICENSE).
