import re
import unittest

from kings_flow import (
    Card,
    Detail,
    Edge,
    Flow,
    HeadLine,
    Kind,
    Labels,
    Options,
    Part,
    Port,
    PortSide,
    Step,
    Tag,
    Tone,
    Value,
    page,
    render,
    script,
    stylesheet,
)
from support import Elements

HOSTILE = '"><img src=x onerror=alert(1)></script></template>'


def flow(**changes) -> Flow:
    values = {
        "cards": (Card("a", "A", steps=(Step("one"),)), Card("b", "B")),
        "edges": (Edge("a", "b", ("x",)),),
    }
    return Flow(**{**values, **changes})


def hostile() -> Flow:
    kind = Kind("k", HOSTILE)
    part = Part(HOSTILE, "javascript:alert(1)")
    detail = Detail(HOSTILE, (part,), HOSTILE)
    tag = Tag(HOSTILE, HOSTILE, HOSTILE, expands=True)
    step = Step(HOSTILE, part, (tag,), (detail,), "javascript:alert(1)")
    line = HeadLine(HOSTILE, title=HOSTILE, legend=HOSTILE)
    return Flow(
        cards=(
            Card("a", HOSTILE, HOSTILE, (tag,), (detail,), (step,), line),
            Card("b", HOSTILE, href="javascript:alert(1)"),
        ),
        edges=(
            Edge(
                "a",
                "b",
                (Value(HOSTILE, kind, "javascript:alert(1)", HOSTILE),),
                note=HOSTILE,
                uncertain=True,
            ),
        ),
        ports=(Port("a", PortSide.IN, HOSTILE, kind, True, (detail,), HOSTILE),),
        name=HOSTILE,
        description=HOSTILE,
        trigger=(HOSTILE,),
        labels=Labels(*[HOSTILE] * len(Labels.__slots__)),
    )


class RenderTest(unittest.TestCase):
    def test_every_text_is_escaped(self):
        html = page(hostile())

        self.assertNotIn("<img", html)
        self.assertNotIn("onerror=alert(1)>", html)
        self.assertEqual(html.count("</script>"), 1)

    def test_unsafe_address_is_drawn_as_text(self):
        html = page(hostile())

        self.assertEqual([a.get("href") for a in Elements(html).tags("a")], [])

    def test_safe_addresses_become_links(self):
        cards = (
            Card("a", "A", steps=(Step("go", href="https://a.example"),)),
            Card("b", "B", href="#there"),
        )

        found = Elements(render(Flow(cards)).drawing).tags("a")

        self.assertEqual([a["href"] for a in found], ["https://a.example", "#there"])

    def test_every_id_starts_with_the_prefix_and_is_unique(self):
        rendered = render(flow(), prefix="cg")

        ids = [a["id"] for _, a in Elements(rendered.drawing + rendered.listing).found if "id" in a]

        self.assertTrue(all(i.startswith("cg-") for i in ids))
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("cg-card-1", ids)

    def test_prefix_and_icon_names_that_could_break_the_markup_are_refused(self):
        self.assertRaises(ValueError, render, flow(), prefix='x" onload="y')
        self.assertRaises(ValueError, render, flow(icons={'x"': "<path/>"}))

    def test_icon_of_the_caller_is_a_symbol_as_it_is(self):
        drawing = render(flow(icons={"dot": '<circle cx="12" cy="12" r="4"/>'})).drawing

        self.assertIn(
            '<symbol id="kf-i-dot" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/></symbol>',
            drawing,
        )

    def test_listing_holds_the_steps_even_when_the_drawing_does_not(self):
        rendered = render(flow(), options=Options(steps=False))

        self.assertNotIn("kf-step", rendered.drawing)
        self.assertIn("one", rendered.listing)

    def test_zoom_and_highlight_can_be_switched_off(self):
        drawing = render(flow(), options=Options(zoom=False, highlight=False)).drawing

        self.assertNotIn("data-kf-zoom", drawing)
        self.assertIn('data-highlight="off"', drawing)

    def test_card_says_whether_it_starts_closed(self):
        steps = (Step("one"),)
        cards = (Card("a", "A", steps=steps), Card("b", "B", steps=steps, open=True))

        drawing = render(Flow(cards), options=Options(open=False)).drawing

        closed = ["data-closed" in a for a in Elements(drawing).classed("kf-card")]
        self.assertEqual(closed, [True, False])

    def test_ports_are_drawn_at_the_sides(self):
        ports = (Port("a", PortSide.IN, "in"), Port("b", PortSide.OUT, "out"))

        found = Elements(render(flow(ports=ports)).drawing)

        self.assertEqual([a["data-side"] for a in found.classed("kf-port")], ["in", "out"])
        self.assertIn("var(--kf-port-w) repeat(2,", found.classed("kf-graph")[0]["style"])

    def test_tone_of_the_head_line_colours_the_card(self):
        cards = (Card("a", "A", line=HeadLine("x", tone=Tone.BLUE)),)

        found = Elements(render(Flow(cards)).drawing)

        self.assertEqual(len(found.classed("kf-tone-blue")), 1)

    def test_listing_and_cards_hold_what_is_otherwise_only_drawn(self):
        example = Flow(
            (
                Card("a", "A", line=HeadLine("linux", title="HEADTITLE")),
                Card("b", "B", tags=(Tag("if", "", "EXPR", expands=True),), steps=(Step("s"),)),
            ),
            (Edge("a", "b", (Value("v", note="VALUENOTE"),), note="EDGENOTE"),),
            (Port("a", PortSide.IN, "p", note="PORTNOTE"),),
            trigger=("TRIGGER",),
        )

        rendered = render(example)

        for text in ("HEADTITLE", "VALUENOTE", "EDGENOTE", "PORTNOTE"):
            with self.subTest(text):
                self.assertIn(text, rendered.listing)
                self.assertIn(text, rendered.drawing.split("<template")[0])
        self.assertIn("TRIGGER", page(example))

    def test_what_a_marker_and_a_port_open_holds_their_notes(self):
        example = flow(
            edges=(Edge("a", "b", (Value("v", note="VALUENOTE"),), note="EDGENOTE"),),
            ports=(Port("a", PortSide.IN, "p", note="PORTNOTE"),),
        )

        opened = "".join(re.findall(r"<template.*?</template>", render(example).drawing, re.DOTALL))

        for text in ("VALUENOTE", "EDGENOTE", "PORTNOTE"):
            with self.subTest(text):
                self.assertIn(text, opened)

    def test_a_title_like_a_placeholder_is_written_as_it_is(self):
        cards = (Card("a", "{target}"), Card("b", "B"))

        drawn = render(flow(cards=cards)).drawing

        self.assertIn("<h3>{target} passes to B</h3>", drawn)

    def test_listing_shows_the_expression_of_a_tag(self):
        card = Card("a", "A", steps=(Step("s", tags=(Tag("if", "", "EXPR", expands=True),)),))

        listing = render(Flow((card,))).listing

        self.assertIn('<span class="kf-expr">EXPR</span>', listing)

    def test_page_prints_without_the_list_and_motion_and_dark_colours_are_set(self):
        html = page(flow())

        self.assertIn("@media print { .kf-page-list { display: none; } }", html)
        self.assertIn("@media (prefers-reduced-motion: reduce)", stylesheet())
        self.assertEqual(stylesheet().count("--kf-hl: #4fc1cb;"), 2)

    def test_an_icon_that_is_no_symbol_is_refused(self):
        kind = Kind("k", "K", icon='x"><img>')
        flows = (
            flow(edges=(Edge("a", "b", (Value("v", kind),)),)),
            flow(ports=(Port("a", PortSide.IN, "p", kind),)),
            flow(cards=(Card("a", "A", line=HeadLine("x", "nope")), Card("b", "B"))),
            flow(cards=(Card("a", "A", details=(Detail("d", (Part("t", icon="nope"),)),)),)),
        )

        for bad in flows:
            with self.subTest(bad), self.assertRaises(ValueError):
                render(bad)

    def test_options_change_the_drawing(self):
        example = flow(cards=(Card("a", "A", steps=(Step("one"),)), Card("b", "B")))
        options = Options(expand_all=False, blocks=True, own_lanes=True, flip_popover=True)

        drawn = render(example, options=options).drawing

        self.assertNotIn("data-kf-all", drawn)
        self.assertIn('data-lanes="own" data-flip', drawn)
        self.assertIn('<span class="kf-block-h">passes on</span>', drawn)

    def test_rendering_is_deterministic(self):
        self.assertEqual(page(flow()), page(flow()))


class AssetsTest(unittest.TestCase):
    def test_page_loads_nothing(self):
        html = page(flow())

        found = Elements(html)
        self.assertFalse([a for t, a in found.found if "src" in a or t == "link"])
        self.assertNotIn("url(", stylesheet())
        self.assertNotIn("@import", stylesheet())

    def test_assets_can_be_inlined(self):
        self.assertNotIn("</script", script().lower())
        self.assertNotIn("</style", stylesheet().lower())


if __name__ == "__main__":
    unittest.main()
