"""The script in headless Chrome."""

import unittest
from itertools import pairwise
from pathlib import Path

from chrome import find_chrome, needs_chrome, run_page
from kings_flow import (
    Card,
    Detail,
    Edge,
    Flow,
    Kind,
    Options,
    Part,
    Port,
    PortSide,
    Step,
    Tag,
    Value,
    page,
    read_flow,
    render,
    script,
    stylesheet,
)
from support import FolderCase

CHROME = find_chrome()
EXAMPLES = Path(__file__).parent.parent / "examples"

DRAWING = """
const graph = document.querySelector('.kf-graph');
out.paths = graph.querySelectorAll('.kf-edges path').length;
const marks = [...graph.querySelectorAll('button.kf-mark')];
out.marks = marks.map((mark) => mark.getAttribute('aria-label'));
marks[0].click();
const pop = document.querySelector('.kf-pop');
out.pop = [pop.hidden, pop.querySelector('li').textContent.trim()];
document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
out.closed = [pop.hidden, document.activeElement === marks[0]];
const head = graph.querySelector('button.kf-head');
const steps = document.getElementById(head.getAttribute('aria-controls'));
const all = document.querySelector('[data-kf-all]');
head.click();
out.shut = [head.getAttribute('aria-expanded'), steps.hidden, all.textContent];
out.highlight = graph.classList.contains('has-hl');
all.click();
out.again = [steps.hidden, all.textContent];
document.querySelector('[data-kf-zoom=in]').click();
graph.querySelector('button.kf-mark').click();
const before = graph.querySelector('button.kf-mark');
graph.querySelector('.kf-card').style.paddingBottom = '40px';
await wait(300);
out.redrawn = !before.isConnected;
out.held = graph.querySelector('button.kf-mark').getAttribute('aria-expanded');
out.zoom = [document.querySelector('.kf-pct').textContent, graph.style.transform];
"""
GENERIC = """
const graph = document.querySelector('.kf-graph');
const box = graph.getBoundingClientRect();
const paths = [...graph.querySelectorAll('.kf-edges path')];
const count = (name) => paths.filter((p) => p.classList.contains(name)).length;
out.lines = [count('kf-solid'), count('kf-dotted'), count('kf-port-line')];
const inside = (rect) => paths.some((path) => {
  for (let at = 4; at < path.getTotalLength() - 4; at += 2) {
    const p = path.getPointAtLength(at);
    if (p.x > rect.left - box.left + 1 && p.x < rect.right - box.left - 1
      && p.y > rect.top - box.top + 1 && p.y < rect.bottom - box.top - 1) return true;
  }
  return false;
});
out.behind = [...graph.querySelectorAll('.kf-card, .kf-port')].filter((e) => inside(e.getBoundingClientRect())).length;
out.lowest = Math.max(...paths.map((p) => p.getBBox().y + p.getBBox().height)) <= graph.offsetHeight;
document.querySelector('[data-kf-all]').click();
await wait(300);
out.redrawn = Math.max(...[...graph.querySelectorAll('.kf-edges path')].map((p) => p.getBBox().y + p.getBBox().height)) <= graph.offsetHeight;
document.querySelector('[data-kf-all]').click();
await wait(300);
out.large = graph.querySelectorAll('.kf-mark.kf-large').length;
out.uncertain = graph.querySelectorAll('.kf-mark.kf-is-uncertain').length;
const port = graph.querySelector('.kf-port');
port.click();
const pop = document.querySelector('.kf-pop');
out.port = [pop.hidden, pop.querySelector('h3').textContent, port.getAttribute('aria-expanded')];
port.click();
out.shut = pop.hidden;
const expand = graph.querySelector('button.kf-expand');
document.querySelector('[data-kf-all]').click();
expand.click();
out.expand = [expand.getAttribute('aria-expanded'), document.getElementById(expand.getAttribute('aria-controls')).hidden];
"""
NARROW = """
const graph = document.querySelector('.kf-graph');
const shown = (s) => getComputedStyle(document.querySelector(s)).display;
out.graph = shown('.kf-graph');
out.marks = graph.querySelectorAll('.kf-mark').length;
out.said = shown('.kf-links');
out.ports = shown('.kf-ports');
out.wide = document.documentElement.scrollWidth <= innerWidth;
"""
OFF = """
const graph = document.querySelector('.kf-graph');
graph.querySelector('.kf-head').click();
out.highlight = graph.classList.contains('has-hl');
out.open = graph.querySelector('button.kf-head').getAttribute('aria-expanded');
out.tools = document.querySelectorAll('.kf-zoom-tools').length;
"""
BEHIND = """
const graph = document.querySelector('.kf-graph');
const box = graph.getBoundingClientRect();
const paths = [...graph.querySelectorAll('.kf-edges path')];
out.hits = [...graph.querySelectorAll('.kf-card, .kf-port')].filter((element) => {
  const r = element.getBoundingClientRect();
  return paths.some((path) => {
    for (let at = 6; at < path.getTotalLength() - 6; at += 2) {
      const p = path.getPointAtLength(at);
      if (p.x > r.left - box.left + 2 && p.x < r.right - box.left - 2
        && p.y > r.top - box.top + 2 && p.y < r.bottom - box.top - 2) return true;
    }
    return false;
  });
}).length;
"""
FOCUS = """
document.querySelector('button.kf-mark').focus();
document.querySelector('.kf-card').style.paddingBottom = '30px';
await wait(300);
out.focus = document.activeElement.classList.contains('kf-mark');
"""
TOP = "out.top = getComputedStyle(document.querySelector('.kf-graph')).paddingTop;"
TWO = """
const roots = [...document.querySelectorAll('.kf')];
const ids = [...document.querySelectorAll('[id]')].map((e) => e.id);
out.repeated = ids.length - new Set(ids).size;
const marks = roots.map((root) => root.querySelector('button.kf-mark'));
const pops = roots.map((root) => root.querySelector('.kf-pop'));
marks[0].click();
marks[1].click();
out.one = pops.map((pop) => pop.hidden);
out.word = pops[1].querySelector('.kf-word').textContent;
pops[1].querySelector('.kf-close').click();
out.closed = [pops[1].hidden, document.activeElement === marks[1]];
marks[0].click();
document.body.click();
out.outside = pops[0].hidden;
roots[1].querySelector('[data-kf-zoom=in]').click();
out.zoom = roots.map((root) => root.querySelector('.kf-pct').textContent);
"""
TAGS = """
const card = document.querySelector('.kf-card').getBoundingClientRect();
out.inside = [...document.querySelectorAll('.kf-card .kf-tag')].every((t) => t.getBoundingClientRect().right <= card.right);
out.wide = document.documentElement.scrollWidth <= innerWidth;
out.expr = [...document.querySelectorAll('.kf-graph .kf-expr')].map((e) => e.hidden);
"""
BELOW = """
const port = document.querySelector('.kf-port');
port.click();
out.above = document.querySelector('.kf-pop').getBoundingClientRect().bottom <= port.getBoundingClientRect().top;
"""
STACKED = """
out.legend = [...document.querySelectorAll('.kf-legend .kf-drawn')].map((e) => getComputedStyle(e).display);
const button = document.querySelector('[data-kf-all]');
out.full = button.offsetWidth === button.parentElement.offsetWidth;
"""


@needs_chrome
class ScriptTest(FolderCase):
    def run_flow(self, flow, script, options=None, width=1400):
        path = self.folder / "page.html"
        path.write_text(page(flow, options=options), encoding="utf-8")
        out = run_page(CHROME, path, script, width=width)
        self.assertNotIn("error", out)
        return out

    def test_lines_popover_cards_and_zoom_work(self):
        flow = Flow(
            (Card("a", "A", steps=(Step("one"),)), Card("b", "B"), Card("c", "C")),
            (Edge("a", "b", ("<b>x</b>",)), Edge("b", "c"), Edge("a", "c", ("far",))),
        )

        out = self.run_flow(flow, DRAWING)

        self.assertEqual(out["paths"], 3)
        self.assertEqual(out["marks"], ["A passes to B: <b>x</b>", "A passes to C: far"])
        self.assertEqual(out["pop"], [False, "<b>x</b>"])
        self.assertEqual(out["closed"], [True, True])
        self.assertEqual(out["shut"], ["false", True, "Expand all"])
        self.assertTrue(out["highlight"])
        self.assertEqual(out["again"], [False, "Collapse all"])
        self.assertEqual((out["redrawn"], out["held"]), (True, "true"))
        self.assertEqual(out["zoom"], ["110%", "scale(1.1)"])

    def test_ports_line_styles_and_uncertain_marks_are_drawn(self):
        flow = read_flow(EXAMPLES / "build-and-release.yml")

        out = self.run_flow(flow, GENERIC, width=1600)

        self.assertEqual(out["lines"], [5, 1, 4])
        self.assertEqual(out["behind"], 0)
        self.assertTrue(out["lowest"])
        self.assertTrue(out["redrawn"])
        self.assertEqual(out["large"], 2)
        self.assertEqual(out["uncertain"], 1)
        self.assertEqual(out["port"], [False, "Run artifact", "true"])
        self.assertTrue(out["shut"])
        self.assertEqual(out["expand"], ["true", False])

    def test_narrow_window_stacks_the_cards_and_says_the_lines_in_words(self):
        flow = read_flow(EXAMPLES / "build-and-release.yml")

        out = self.run_flow(flow, NARROW, width=500)

        self.assertEqual(
            out, {"graph": "block", "marks": 0, "said": "block", "ports": "none", "wide": True}
        )

    def test_highlight_zoom_and_open_can_be_switched_off(self):
        flow = Flow((Card("a", "A", steps=(Step("one"),)),))

        out = self.run_flow(flow, OFF, Options(highlight=False, zoom=False, open=False))

        self.assertEqual(out, {"highlight": False, "open": "true", "tools": 0})

    def test_many_ports_on_a_middle_card_stay_clear_of_the_cards(self):
        for side in PortSide:
            with self.subTest(side):
                flow = Flow(
                    tuple(Card(k, k, steps=(Step("s"),)) for k in "abc"),
                    (Edge("a", "b"), Edge("b", "c")),
                    tuple(Port("b", side, f"p{n}") for n in range(20)),
                )

                out = self.run_flow(flow, BEHIND, width=2000)

                self.assertEqual(out["hits"], 0)

    def test_many_edges_past_a_column_are_squeezed_into_the_gap(self):
        keys = [f"t{n}" for n in range(20)]
        flow = Flow(
            tuple(Card(k, k) for k in ["a", "b", *keys]),
            (Edge("a", "b"), *(Edge(source, k) for k in keys for source in "ab")),
        )

        out = self.run_flow(flow, BEHIND, width=2000)

        self.assertEqual(out["hits"], 0)

    def test_own_lanes_give_each_skipping_edge_a_lane(self):
        keys = "abcde"
        flow = Flow(
            tuple(Card(k, k) for k in keys),
            (*(Edge(a, b) for a, b in pairwise(keys)), Edge("a", "c"), Edge("c", "e")),
        )

        tops = [self.run_flow(flow, TOP, Options(own_lanes=own))["top"] for own in (False, True)]

        self.assertEqual(tops, ["40px", "68px"])

    def test_a_redraw_keeps_the_focus_on_a_marker(self):
        flow = Flow((Card("a", "A"), Card("b", "B")), (Edge("a", "b", ("x",)),))

        out = self.run_flow(flow, FOCUS)

        self.assertTrue(out["focus"])

    def test_two_drawings_in_one_page_work_apart(self):
        kind = Kind("k", "thing", word="thing")
        flow = Flow((Card("a", "A"), Card("b", "B")), (Edge("a", "b", (Value("v", kind),)),))
        parts = [render(flow, prefix=name).drawing for name in ("one", "two")]
        path = self.folder / "two.html"
        path.write_text(
            f"<!doctype html><html><head><style>{stylesheet()}</style></head><body>"
            f"{''.join(parts)}<script>{script()}</script></body></html>",
            encoding="utf-8",
        )

        out = run_page(CHROME, path, TWO)

        self.assertEqual(
            out,
            {
                "repeated": 0,
                "one": [True, False],
                "word": "thing",
                "closed": [True, True],
                "outside": True,
                "zoom": ["100%", "110%"],
            },
        )

    def test_long_tag_stays_in_its_card_and_its_expression_is_shut_by_the_script(self):
        text = "matrix: " + ", ".join(["architecture"] * 8)
        tags = (Tag(text, text), Tag("if", "c", "a == b", expands=True))
        flow = Flow((Card("a", "A", steps=(Step("s", tags=tags),), tags=tags[:1]),))

        for width in (1400, 500):
            with self.subTest(width):
                out = self.run_flow(flow, TAGS, width=width)

                self.assertEqual(out, {"inside": True, "wide": True, "expr": [True]})

    def test_popover_goes_above_when_asked_and_there_is_no_room_below(self):
        details = tuple(Detail(f"d{n}", (Part("x"),)) for n in range(12))
        flow = Flow((Card("a", "A"),), ports=(Port("a", PortSide.IN, "p", details=details),))

        for flip in (False, True):
            with self.subTest(flip):
                out = self.run_flow(flow, BELOW, Options(flip_popover=flip))

                self.assertEqual(out["above"], flip)

    def test_narrow_legend_and_button_follow_their_tokens(self):
        flow = Flow((Card("a", "A", steps=(Step("s"),)), Card("b", "B")), (Edge("a", "b"),))
        path = self.folder / "page.html"
        tokens = "<style>:root { --kf-narrow-drawn: inline-flex; --kf-narrow-btn: 100%; }</style>"
        path.write_text(page(flow).replace("</head>", f"{tokens}</head>"), encoding="utf-8")

        out = run_page(CHROME, path, STACKED, width=500)

        self.assertEqual(out["legend"], ["flex"])
        self.assertTrue(out["full"])

    def test_print_shows_what_is_shut_and_hides_the_lines(self):
        css = stylesheet()
        printed = css[css.index("@media print") :]

        self.assertIn(".kf-graph .kf-expr[hidden] { display: block !important; }", printed)
        self.assertIn(".kf-edges", printed)


if __name__ == "__main__":
    unittest.main()
