"""The script in headless Chrome."""

import re
import unittest
from itertools import pairwise
from pathlib import Path

from chrome import _headless, find_chrome, needs_chrome, run_page
from support import FolderCase
from yaml2flow import (
    Card,
    Detail,
    Edge,
    Flow,
    HeadLine,
    Kind,
    Options,
    Part,
    Port,
    PortSide,
    StackBy,
    Step,
    Tag,
    Tone,
    Value,
    page,
    read_flow,
    render,
    script,
    stylesheet,
)

CHROME = find_chrome()
EXAMPLES = Path(__file__).parent.parent / "examples"

PRINTS = """
const root = document.querySelector('.yf');
const paths = () => root.querySelectorAll('.yf-edges path').length;
const before = root.cloneNode().outerHTML;
out.paths = [paths()];
for (const name of ['beforeprint', 'afterprint']) {
  window.dispatchEvent(new Event(name));
  out.paths.push(paths());
}
const after = root.cloneNode();
if (!after.getAttribute('style')) after.removeAttribute('style');
out.same = after.outerHTML === before;
"""

DRAWING = """
const graph = document.querySelector('.yf-graph');
out.paths = graph.querySelectorAll('.yf-edges path').length;
const marks = [...graph.querySelectorAll('button.yf-mark')];
out.marks = marks.map((mark) => mark.getAttribute('aria-label'));
marks[0].click();
const pop = document.querySelector('.yf-pop');
out.pop = [pop.hidden, pop.querySelector('li').textContent.trim()];
document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
out.closed = [pop.hidden, document.activeElement === marks[0]];
const head = graph.querySelector('button.yf-head');
const steps = document.getElementById(head.getAttribute('aria-controls'));
const all = document.querySelector('[data-yf-all]');
head.click();
out.shut = [head.getAttribute('aria-expanded'), steps.hidden, all.textContent];
out.highlight = graph.classList.contains('has-hl');
all.click();
out.again = [steps.hidden, all.textContent];
document.querySelector('[data-yf-zoom=in]').click();
graph.querySelector('button.yf-mark').click();
const before = graph.querySelector('button.yf-mark');
graph.querySelector('.yf-card').style.paddingBottom = '40px';
await wait(300);
out.redrawn = !before.isConnected;
out.held = graph.querySelector('button.yf-mark').getAttribute('aria-expanded');
out.zoom = [document.querySelector('.yf-pct').textContent, graph.style.transform];
"""
GENERIC = """
const graph = document.querySelector('.yf-graph');
const box = graph.getBoundingClientRect();
const paths = [...graph.querySelectorAll('.yf-edges path')];
const count = (name) => paths.filter((p) => p.classList.contains(name)).length;
out.lines = [count('yf-solid'), count('yf-dotted'), count('yf-port-line')];
const inside = (rect) => paths.some((path) => {
  for (let at = 4; at < path.getTotalLength() - 4; at += 2) {
    const p = path.getPointAtLength(at);
    if (p.x > rect.left - box.left + 1 && p.x < rect.right - box.left - 1
      && p.y > rect.top - box.top + 1 && p.y < rect.bottom - box.top - 1) return true;
  }
  return false;
});
out.behind = [...graph.querySelectorAll('.yf-card, .yf-port')].filter((e) => inside(e.getBoundingClientRect())).length;
out.lowest = Math.max(...paths.map((p) => p.getBBox().y + p.getBBox().height)) <= graph.offsetHeight;
document.querySelector('[data-yf-all]').click();
await wait(300);
out.redrawn = Math.max(...[...graph.querySelectorAll('.yf-edges path')].map((p) => p.getBBox().y + p.getBBox().height)) <= graph.offsetHeight;
document.querySelector('[data-yf-all]').click();
await wait(300);
out.large = graph.querySelectorAll('.yf-mark.yf-large').length;
out.uncertain = graph.querySelectorAll('.yf-mark.yf-is-uncertain').length;
const port = graph.querySelector('.yf-port');
port.click();
const pop = document.querySelector('.yf-pop');
out.port = [pop.hidden, pop.querySelector('h3').textContent, port.getAttribute('aria-expanded')];
port.click();
out.shut = pop.hidden;
const expand = graph.querySelector('button.yf-expand');
document.querySelector('[data-yf-all]').click();
expand.click();
out.expand = [expand.getAttribute('aria-expanded'), document.getElementById(expand.getAttribute('aria-controls')).hidden];
"""
NARROW = """
const graph = document.querySelector('.yf-graph');
const shown = (s) => getComputedStyle(document.querySelector(s)).display;
out.graph = shown('.yf-graph');
out.marks = graph.querySelectorAll('.yf-mark').length;
out.said = shown('.yf-links');
out.ports = shown('.yf-ports');
out.wide = document.documentElement.scrollWidth <= innerWidth;
"""
OFF = """
const graph = document.querySelector('.yf-graph');
graph.querySelector('.yf-head').click();
out.highlight = graph.classList.contains('has-hl');
out.open = graph.querySelector('button.yf-head').getAttribute('aria-expanded');
out.tools = document.querySelectorAll('.yf-zoom-tools').length;
"""
BEHIND = """
const graph = document.querySelector('.yf-graph');
const box = graph.getBoundingClientRect();
const paths = [...graph.querySelectorAll('.yf-edges path')];
out.hits = [...graph.querySelectorAll('.yf-card, .yf-port')].filter((element) => {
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
document.querySelector('button.yf-mark').focus();
document.querySelector('.yf-card').style.paddingBottom = '30px';
await wait(300);
out.focus = document.activeElement.classList.contains('yf-mark');
"""
TOP = "out.top = getComputedStyle(document.querySelector('.yf-graph')).paddingTop;"
TWO = """
const roots = [...document.querySelectorAll('.yf')];
const ids = [...document.querySelectorAll('[id]')].map((e) => e.id);
out.repeated = ids.length - new Set(ids).size;
const marks = roots.map((root) => root.querySelector('button.yf-mark'));
const pops = roots.map((root) => root.querySelector('.yf-pop'));
marks[0].click();
marks[1].click();
out.one = pops.map((pop) => pop.hidden);
out.word = pops[1].querySelector('.yf-word').textContent;
pops[1].querySelector('.yf-close').click();
out.closed = [pops[1].hidden, document.activeElement === marks[1]];
marks[0].click();
document.body.click();
out.outside = pops[0].hidden;
roots[1].querySelector('[data-yf-zoom=in]').click();
out.zoom = roots.map((root) => root.querySelector('.yf-pct').textContent);
"""
TAGS = """
const card = document.querySelector('.yf-card').getBoundingClientRect();
out.inside = [...document.querySelectorAll('.yf-card .yf-tag')].every((t) => t.getBoundingClientRect().right <= card.right);
out.wide = document.documentElement.scrollWidth <= innerWidth;
out.expr = [...document.querySelectorAll('.yf-graph .yf-expr')].map((e) => e.hidden);
"""
BELOW = """
const port = document.querySelector('.yf-port');
port.click();
out.above = document.querySelector('.yf-pop').getBoundingClientRect().bottom <= port.getBoundingClientRect().top;
"""
STACKED = """
out.legend = [...document.querySelectorAll('.yf-legend .yf-drawn')].map((e) => getComputedStyle(e).display);
const button = document.querySelector('[data-yf-all]');
out.full = button.offsetWidth === button.parentElement.offsetWidth;
"""
TURNS = """
const paths = [...document.querySelectorAll('.yf-edges path:not(.yf-port-line)')];
const [first] = [...document.querySelectorAll('.yf-card')].map((c) => c.getBoundingClientRect());
const wide = [...document.querySelectorAll('.yf-card')].map((c) => c.getBoundingClientRect());
const origin = document.querySelector('.yf-graph').getBoundingClientRect().left;
const turns = paths.filter((p) => p.getAttribute('d').includes('Q'))
  .map((p) => [...p.getAttribute('d').matchAll(/Q([\\d.]+) /g)].map((m) => Number(m[1])));
out.fromSource = turns.map((t) => Math.round(t[0] - (first.right - origin)));
out.toTarget = turns.map((t) => Math.round(wide[2].left - origin - t[2]));
"""
APART = """
const down = [...document.querySelectorAll('.yf-edges path')].map((path) => {
  const runs = [];
  let y = 0, x = 0;
  for (const [, op, args] of path.getAttribute('d').matchAll(/([MHVQ])([^MHVQ]+)/g)) {
    const n = args.trim().split(/ +/).map(Number);
    if (op === 'V') runs.push([Math.round(x * 10), Math.min(y, n[0]), Math.max(y, n[0])]);
    if (op === 'H') x = n[0]; else if (op === 'V') y = n[0]; else { x = n[n.length - 2]; y = n[n.length - 1]; }
  }
  return runs;
}).flatMap((runs, at) => runs.map((run) => [...run, at]));
out.runs = down.length;
// two runs closer than 2px read as one line
out.overlaps = down.filter((a) => down.some((b) => a[3] !== b[3] && Math.abs(a[0] - b[0]) < 20
  && Math.min(a[2], b[2]) - Math.max(a[1], b[1]) > 1)).length;
"""
ROOM = """
const graph = document.querySelector('.yf-graph');
out.room = Math.max(...[...graph.querySelectorAll('.yf-edges path')].map((p) => p.getBBox().y + p.getBBox().height)) <= graph.offsetHeight;
"""
STACKS = "out.graph = getComputedStyle(document.querySelector('.yf-graph')).display;"
FILLS = """
const graph = document.querySelector('.yf-graph');
out.graph = getComputedStyle(graph).display;
out.fills = [...graph.querySelectorAll('.yf-card')].every((c) => c.offsetWidth === graph.offsetWidth);
"""
INSIDE = "out.inside = document.querySelector('.yf').offsetWidth <= innerWidth;"
# How far the line of a port goes up or down from the side of the card it belongs to.
BESIDE = """
const graph = document.querySelector('.yf-graph');
const origin = graph.getBoundingClientRect().left;
const port = document.querySelector('.yf-port');
const card = document.querySelector(`.yf-card[data-card="${port.dataset.card}"]`).getBoundingClientRect();
const turns = [...document.querySelector('.yf-port-line').getAttribute('d').matchAll(/Q([\\d.]+) /g)];
out.beside = port.dataset.side === 'out' ? Math.round(Number(turns[0][1]) - (card.right - origin))
  : Math.round(card.left - origin - Number(turns[turns.length - 1][1]));
"""
RECT = re.compile(
    rb"/Rect \[([\d.]+) [\d.]+ [\d.]+ [\d.]+\][^>]*?/URI \(https://([a-z]+)\.example", re.S
)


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
        tokens = "<style>:root { --yf-narrow-drawn: inline-flex; --yf-narrow-btn: 100%; }</style>"
        path.write_text(page(flow).replace("</head>", f"{tokens}</head>"), encoding="utf-8")

        out = run_page(CHROME, path, STACKED, width=500)

        self.assertEqual(out["legend"], ["flex"])
        self.assertTrue(out["full"])

    def chain(self, *extra):
        keys = "abc"
        steps = (Step("s"),)
        return Flow(
            tuple(Card(k, k, steps=steps) for k in keys),
            (Edge("a", "b"), Edge("b", "c"), Edge("a", "c")),
            extra,
        )

    def test_skipping_edge_can_turn_next_to_its_target(self):
        near = self.run_flow(self.chain(), TURNS, Options(turn_at_target=True))
        far = self.run_flow(self.chain(), TURNS)

        self.assertEqual(near["fromSource"], far["fromSource"])
        self.assertEqual(near["toTarget"], [14])
        self.assertGreater(far["toTarget"][0], near["toTarget"][0])

    def test_lines_of_a_port_and_of_an_edge_do_not_run_over_each_other(self):
        flow = Flow(
            tuple(Card(k, k, steps=(Step("s"),) * (6 if k == "d" else 1)) for k in "abcde"),
            (Edge("a", "b"), Edge("b", "c"), Edge("a", "d"), Edge("d", "e"), Edge("b", "d")),
            (Port("b", PortSide.OUT, "p"),),
        )

        out = self.run_flow(flow, APART, width=2000)

        self.assertGreater(out["runs"], 3)
        self.assertEqual(out["overlaps"], 0)

    def test_short_graph_makes_room_for_the_lines_below_its_cards(self):
        flow = Flow(
            (Card("a", "a"), Card("b", "b")),
            (Edge("a", "b"),),
            (Port("a", PortSide.OUT, "p"),),
        )

        out = self.run_flow(flow, ROOM)

        self.assertTrue(out["room"])

    def printed(self, options, stack_at=720):
        """Where the links of two linked cards land on paper 600 pixels wide, by their host."""
        cards = (
            Card("a", "A", href="https://a.example"),
            Card("b", "B", href="https://b.example"),
        )
        drawing = str(render(Flow(cards, (Edge("a", "b"),)), options=options).drawing)
        # A link inside a button leaves a trace on paper only while the button is shown.
        drawing = drawing.replace("<span>Fit</span>", '<a href="https://fit.example">Fit</a>')
        path, pdf = self.folder / "print.html", self.folder / "print.pdf"
        path.write_text(
            f"<!doctype html><style>{stylesheet(stack_at=stack_at)} @page {{ size: 600px 900px;"
            f" margin: 0 }} body {{ margin: 0 }}</style>{drawing}<script>{script()}</script>",
            encoding="utf-8",
        )
        _headless(CHROME, path, "--virtual-time-budget=3000", f"--print-to-pdf={pdf}")
        return {host.decode(): float(x) for x, host in RECT.findall(pdf.read_bytes())}

    def test_paper_gets_one_column_unless_the_drawing_is_kept(self):
        for stack_by in StackBy:
            with self.subTest(stack_by):
                column = self.printed(Options(stack_by=stack_by))
                kept = self.printed(Options(stack_by=stack_by, print_drawing=True))

                self.assertEqual(sorted(column), ["a", "b"])
                self.assertAlmostEqual(column["a"], column["b"], delta=2)
                self.assertEqual(sorted(kept), ["a", "b"])
                self.assertGreater(kept["b"] - kept["a"], 100)

    def test_narrow_window_draws_the_lines_only_while_a_kept_drawing_prints(self):
        for stack_by in StackBy:
            for kept, expected in ((True, [0, 3, 0]), (False, [0, 0, 0])):
                with self.subTest(stack_by, kept=kept):
                    options = Options(stack_by=stack_by, print_drawing=kept)

                    out = self.run_flow(self.chain(), PRINTS, options, width=500)

                    self.assertEqual(out["paths"], expected)
                    self.assertTrue(out["same"])

    def test_script_in_the_page_twice_leaves_the_screen_as_it_was_after_printing(self):
        path = self.folder / "twice.html"
        html = page(self.chain(), options=Options(print_drawing=True))
        path.write_text(
            html.replace("</body>", f"<script>{script()}</script></body>"), encoding="utf-8"
        )

        out = run_page(CHROME, path, PRINTS, width=500)

        self.assertEqual(out["paths"], [0, 3, 0])
        self.assertTrue(out["same"])

    def test_paper_that_keeps_the_drawing_gets_no_scroll_shade(self):
        sheet = stylesheet()
        paper = sheet[sheet.index("@media print") :]

        for side in ("before", "after"):
            self.assertRegex(
                paper, rf"\[data-print\]\) \.yf-figure::{side}[^{{]*\{{ display: none !important"
            )

    def test_paper_width_does_not_stack_a_kept_viewport_drawing(self):
        # Headless Chrome answers a width query on paper with the width of US Letter, 816px.
        kept = self.printed(Options(stack_by=StackBy.VIEWPORT, print_drawing=True), stack_at=900)

        self.assertGreater(kept["b"] - kept["a"], 100)

    def test_viewport_stacks_the_cards_of_a_narrow_window_over_its_whole_width(self):
        options = Options(stack_by=StackBy.VIEWPORT)

        out = self.run_flow(self.chain(), FILLS, options, width=500)

        self.assertEqual(out, {"graph": "block", "fills": True})

    def test_viewport_drawing_does_not_widen_a_grid_item(self):
        keys = [str(n) for n in range(8)]
        flow = Flow(tuple(Card(k, k) for k in keys), tuple(map(Edge, keys, keys[1:])))
        path = self.folder / "page.html"
        html = page(flow, options=Options(stack_by=StackBy.VIEWPORT))
        path.write_text(
            html.replace("</head>", "<style>main { display: grid; }</style></head>"),
            encoding="utf-8",
        )

        out = run_page(CHROME, path, INSIDE)

        self.assertTrue(out["inside"])

    def test_port_line_shares_no_count_with_edges_that_stay_above_it(self):
        flow = Flow(
            tuple(Card(k, k) for k in ("a", "low", "b", "c")),
            (Edge("a", "b"), Edge("low", "b"), Edge("b", "c"), Edge("a", "c")),
            (Port("low", PortSide.OUT, "p"),),
        )

        out = self.run_flow(flow, BESIDE, width=2000)

        self.assertEqual(out["beside"], 14)

    def test_entering_port_line_counts_from_its_side_with_a_place_to_spare(self):
        flow = Flow(
            tuple(Card(k, k) for k in ("a", "b", "c", "low")),
            (Edge("a", "b"), Edge("b", "c"), Edge("b", "low"), Edge("a", "low")),
            (Port("c", PortSide.IN, "p"),),
        )
        path = self.folder / "page.html"
        html = page(flow).replace("</head>", "<style>.yf { --yf-gap: 24px; }</style></head>")
        path.write_text(html, encoding="utf-8")

        out = run_page(CHROME, path, BESIDE, width=2000)

        self.assertEqual(out["beside"], 10)

    def test_lines_of_cards_of_both_borders_in_a_column_do_not_run_over_each_other(self):
        thin = HeadLine("x", tone=Tone.PLAIN)
        wide = HeadLine("x", tone=Tone.AMBER)
        flow = Flow(
            (
                Card("a", "a", line=thin),
                Card("d", "d", line=wide),
                Card("b", "b"),
                Card("c", "c"),
                Card("e", "e"),
            ),
            (
                Edge("a", "b"),
                Edge("d", "b"),
                Edge("b", "c"),
                Edge("b", "e"),
                Edge("a", "c"),
                Edge("d", "e"),
            ),
        )

        out = self.run_flow(flow, APART, Options(turn_at_target=True, own_lanes=True), width=2000)

        self.assertEqual(out["overlaps"], 0)

    def test_width_that_stacks_is_that_of_the_drawing_or_of_the_window(self):
        flow = self.chain()
        for stack_by, expected in ((StackBy.CONTAINER, "block"), (StackBy.VIEWPORT, "grid")):
            with self.subTest(stack_by):
                path = self.folder / "page.html"
                html = page(flow, options=Options(stack_by=stack_by))
                narrow = "<style>.yf { max-width: 600px; }</style></head>"
                path.write_text(html.replace("</head>", narrow), encoding="utf-8")

                out = run_page(CHROME, path, STACKS)

                self.assertEqual(out["graph"], expected)

    def test_print_shows_what_is_shut_and_hides_the_lines(self):
        css = stylesheet()
        printed = css[css.index("@media print") :]

        self.assertIn(".yf-graph .yf-expr[hidden] { display: block !important; }", printed)
        self.assertIn(".yf-edges", printed)


if __name__ == "__main__":
    unittest.main()
