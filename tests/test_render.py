import re
import unittest

from support import Elements
from yaml2flow import (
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
    StackBy,
    Step,
    Tag,
    Tone,
    TrustedLink,
    Value,
    page,
    render,
    script,
    stylesheet,
)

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
            '<symbol id="yf-i-dot" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/></symbol>',
            drawing,
        )

    def test_listing_holds_the_steps_even_when_the_drawing_does_not(self):
        rendered = render(flow(), options=Options(steps=False))

        self.assertNotIn("yf-step", rendered.drawing)
        self.assertIn("one", rendered.listing)

    def test_zoom_and_highlight_can_be_switched_off(self):
        drawing = render(flow(), options=Options(zoom=False, highlight=False)).drawing

        self.assertNotIn("data-yf-zoom", drawing)
        self.assertIn('data-highlight="off"', drawing)

    def test_card_says_whether_it_starts_closed(self):
        steps = (Step("one"),)
        cards = (Card("a", "A", steps=steps), Card("b", "B", steps=steps, open=True))

        drawing = render(Flow(cards), options=Options(open=False)).drawing

        closed = ["data-closed" in a for a in Elements(drawing).classed("yf-card")]
        self.assertEqual(closed, [True, False])

    def test_ports_are_drawn_at_the_sides(self):
        ports = (Port("a", PortSide.IN, "in"), Port("b", PortSide.OUT, "out"))

        found = Elements(render(flow(ports=ports)).drawing)

        self.assertEqual([a["data-side"] for a in found.classed("yf-port")], ["in", "out"])
        self.assertIn("var(--yf-port-w) repeat(2,", found.classed("yf-graph")[0]["style"])

    def test_tone_of_the_head_line_colours_the_card(self):
        cards = (Card("a", "A", line=HeadLine("x", tone=Tone.BLUE)),)

        found = Elements(render(Flow(cards)).drawing)

        self.assertEqual(len(found.classed("yf-tone-blue")), 1)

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

        self.assertIn('<span class="yf-expr">EXPR</span>', listing)

    def test_page_prints_without_the_list_and_motion_and_dark_colours_are_set(self):
        html = page(flow())

        self.assertIn("@media print { .yf-page-list { display: none; } }", html)
        self.assertIn("@media (prefers-reduced-motion: reduce)", stylesheet())
        self.assertEqual(stylesheet().count("--yf-hl: #4fc1cb;"), 2)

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

        self.assertNotIn("data-yf-all", drawn)
        self.assertIn('data-lanes="own" data-flip', drawn)
        self.assertIn('<span class="yf-block-h">passes on</span>', drawn)

    def test_rendering_is_deterministic(self):
        self.assertEqual(page(flow()), page(flow()))


def extras() -> Flow:
    """A flow that uses every text a caller can give beyond the basic ones."""
    part = Part(HOSTILE, "javascript:alert(1)", icon="value")
    fact = Detail(HOSTILE, (part,), HOSTILE, ((part,), (Part(HOSTILE, code=True),)))
    tag = Tag("if", "", HOSTILE, expands=True, name=HOSTILE)
    cards = (
        Card("a", HOSTILE, steps=(Step("s", tags=(tag,)),)),
        Card("b", HOSTILE, href="b.html", link_name=HOSTILE),
        Card("c", "C", line=HeadLine("x", tooltip=HOSTILE), count_empty=True),
    )
    return Flow(
        cards,
        (Edge("a", "b", ("v",), uncertain=True, aside=((part,),)), Edge("b", "c")),
        (Port("a", PortSide.IN, HOSTILE, uncertain=True, fact=fact, name_note=HOSTILE),),
        labels=Labels(**dict.fromkeys(Labels.__slots__, HOSTILE)),
    )


EVERY_OPTION = Options(
    stacked_facts=True,
    blocks=True,
    code_titles=True,
    legend_order=(HOSTILE,),
    scroll_icon="value",
    turn_at_target=True,
    print_drawing=True,
    stack_by=StackBy.VIEWPORT,
)


class AdditionsTest(unittest.TestCase):
    def test_every_added_text_is_escaped_and_no_address_gets_through(self):
        html = page(extras(), options=EVERY_OPTION)

        self.assertNotIn("<img", html)
        self.assertEqual(html.count("</script>"), 1)
        self.assertEqual([a.get("href") for a in Elements(html).tags("a")], ["b.html", "b.html"])

    def test_fact_of_a_port_replaces_the_line_built_for_it(self):
        fact = Detail("HEAD", (Part("NAME"),), "maybe", ((Part("UNDER"),),))
        port = Port(
            "a", PortSide.OUT, "p", note="NOTE", details=(Detail("d", (Part("D"),)),), fact=fact
        )

        listing = render(
            flow(ports=(port,)), options=Options(stacked_facts=True, blocks=True)
        ).listing

        self.assertIn(
            '<span class="yf-who"><strong>HEAD</strong> <span class="yf-tag yf-uncertain">maybe</span> </span><span>NAME</span><span class="yf-under"><span>UNDER</span></span>',
            listing,
        )
        self.assertNotIn("NOTE", listing)
        self.assertNotIn("<span>D</span>", listing)

    def test_label_can_go_without_a_colon(self):
        listing = render(flow(labels=Labels(colon=""))).listing

        self.assertIn("<strong>Passes to B</strong>", listing)

    def test_note_aside_is_only_in_what_the_marker_opens(self):
        edge = Edge("a", "b", ("x",), aside=((Part("ASIDE "), Part("code", code=True)),))

        rendered = render(flow(edges=(edge,)))

        self.assertIn(
            '<p class="yf-note"><span>ASIDE </span><code>code</code></p>', rendered.drawing
        )
        self.assertNotIn("ASIDE", rendered.listing)

    def test_edge_with_only_a_note_aside_has_a_marker(self):
        drawing = render(flow(edges=(Edge("a", "b", aside=((Part("why"),),)),))).drawing

        self.assertIn('data-label="Note from A: why"', drawing)

    def test_uncertain_note_and_said_value_replace_the_words(self):
        labels = Labels(uncertain_note="Maybe.", said_value="{kind} {value}")
        kind = Kind("k", "K", word="file")
        edge = Edge("a", "b", (Value("x", kind),), uncertain=True)

        drawing = render(flow(edges=(edge,), labels=labels)).drawing

        self.assertIn('<p class="yf-note">Maybe.</p>', drawing)
        self.assertIn('data-label="A may pass to B: file x"', drawing)

    def test_titles_of_a_marker_can_be_code(self):
        cards = (Card("a", "<a>"), Card("b", "B"))

        drawing = render(flow(cards=cards), options=Options(code_titles=True)).drawing

        self.assertIn("<h3><code>&lt;a&gt;</code> passes to <code>B</code></h3>", drawing)

    def test_port_says_its_own_words(self):
        port = Port("a", PortSide.IN, "p", uncertain=True, name_note="may arrive")

        drawing = render(flow(ports=(port,))).drawing

        self.assertIn('aria-label="Value: p (may arrive)"', drawing)

    def test_card_link_expanding_tag_and_head_line_have_their_own_names(self):
        tag = Tag("if", "", "x", expands=True, name="Condition 1")
        cards = (
            Card("a", "A", steps=(Step("s", tags=(tag,)),), line=HeadLine("h", tooltip="TIP")),
            Card("b", "B", href="b.html", link_name="Opens B"),
        )

        rendered = render(Flow(cards))

        self.assertIn('aria-label="Condition 1"', rendered.drawing)
        self.assertIn('href="b.html" aria-label="Opens B"', rendered.drawing)
        self.assertIn('title="TIP"', rendered.drawing)
        self.assertNotIn("TIP", rendered.listing)

    def test_steps_take_the_id_the_card_gives(self):
        tag = Tag("if", "", "x", expands=True)
        card = Card("a", "A", steps=(Step("s", tags=(tag,)),), steps_id="page-steps-a")

        drawing = render(Flow((card,))).drawing

        ids = [a["id"] for _, a in Elements(drawing).found if "id" in a]
        self.assertIn("page-steps-a", ids)
        self.assertIn("page-steps-a.if-1-1", ids)

    def test_card_can_say_that_it_has_no_steps(self):
        cards = (Card("a", "A", count_empty=True), Card("b", "B"))

        drawing = render(Flow(cards)).drawing

        self.assertIn("0 steps", drawing)
        self.assertIn("data-yf-all", drawing)
        self.assertEqual(drawing.count('<ol class="yf-steps"'), 1)

    def test_legend_follows_the_given_order_in_the_places_it_names(self):
        cards = (
            Card("a", "A", line=HeadLine("x", legend="second")),
            Card("b", "B", line=HeadLine("y", legend="first")),
        )
        options = Options(legend_order=("first", "second"))

        drawing = render(Flow(cards, (Edge("a", "b"),)), options=options).drawing

        self.assertLess(drawing.index("first</li>"), drawing.index("second</li>"))
        self.assertLess(drawing.index("second</li>"), drawing.index("comes after</li>"))

    def test_view_drawing_and_scroll_words_can_be_given(self):
        labels = Labels(view_name="VIEW", drawing_name="Run: {order}", scroll_hint="MORE")

        drawing = render(flow(labels=labels), options=Options(scroll_icon="value")).drawing

        self.assertIn('aria-label="VIEW"', drawing)
        self.assertIn('aria-label="Run: A, B"', drawing)
        self.assertIn('<p class="yf-more" hidden>MORE <svg class="yf-icon"', drawing)

    def test_unknown_icon_of_an_addition_is_refused(self):
        part = Part("x", icon="nope")
        cases = (
            (flow(edges=(Edge("a", "b", ("v",), aside=((part,),)),)), None),
            (flow(ports=(Port("a", PortSide.IN, "p", fact=Detail("", lines=((part,),))),)), None),
            (flow(), Options(scroll_icon="nope")),
        )

        for bad, options in cases:
            with self.subTest(bad), self.assertRaises(ValueError):
                render(bad, options=options)

    def test_stack_width_and_viewport_are_in_the_sheet(self):
        sheet = stylesheet(stack_at=500)

        self.assertIn("@container yf (max-width: 500px)", sheet)
        self.assertIn("@media screen and (max-width: 500px)", sheet)
        self.assertNotIn("max-width: 720px)", sheet)
        self.assertEqual(stylesheet(), stylesheet(stack_at=720))

    def test_stacking_rules_of_the_window_match_those_of_the_drawing(self):
        sheet = stylesheet()
        own = sheet[sheet.index("@container yf") : sheet.index("/* the same, decided")]
        window = sheet[
            sheet.index("@media screen and (max-width: 720px)") : sheet.index("@media print")
        ]

        def bodies(block: str) -> list[str]:
            return re.findall(r"^  [^/\n][^{\n]*(\{.*\})$", block, re.MULTILINE)

        self.assertEqual(bodies(window), bodies(own))
        self.assertGreater(len(bodies(own)), 10)

    def test_aside_of_merged_edges_keeps_each_line_once(self):
        both, second = (Part("one "), Part("two")), (Part("two"),)
        edges = (
            Edge("a", "b", ("x",), aside=(both,)),
            Edge("a", "b", ("y",), aside=(both, second)),
        )

        drawing = render(flow(edges=edges)).drawing

        self.assertEqual(drawing.count('<p class="yf-note">'), 2)
        self.assertIn('<p class="yf-note"><span>one </span><span>two</span></p>', drawing)
        self.assertIn('<p class="yf-note"><span>two</span></p>', drawing)

    def test_card_that_is_only_a_link_asks_for_no_expand_button(self):
        card = Card("a", "A", href="a.html", count_empty=True)

        drawing = render(Flow((card,))).drawing

        self.assertNotIn("data-yf-all", drawing)
        self.assertIn('<a class="yf-head"', drawing)

    def test_head_line_title_is_its_tooltip(self):
        card = Card("a", "A", line=HeadLine("h", title="TITLE"))

        self.assertIn('<span class="yf-line" title="TITLE">', render(Flow((card,))).drawing)

    def test_uncertain_port_says_the_given_note(self):
        port = Port("a", PortSide.IN, "p", uncertain=True)
        labels = Labels(uncertain_note="Maybe.")

        drawing = render(flow(edges=(), ports=(port,), labels=labels)).drawing

        self.assertIn('<p class="yf-note">Maybe.</p>', drawing)

    def test_certain_port_says_its_name_note(self):
        port = Port("a", PortSide.IN, "p", name_note="kept")

        self.assertIn('aria-label="Value: p (kept)"', render(flow(ports=(port,))).drawing)

    def test_uncertain_marker_has_code_titles_too(self):
        edges = (Edge("a", "b", ("x",), uncertain=True),)

        drawing = render(flow(edges=edges), options=Options(code_titles=True)).drawing

        self.assertIn("<h3><code>A</code> may pass to <code>B</code></h3>", drawing)

    def test_stacked_facts_leave_what_a_card_comes_after_on_one_line(self):
        for blocks in (False, True):
            with self.subTest(blocks=blocks):
                options = Options(stacked_facts=True, blocks=blocks)

                listing = render(flow(), options=options).listing

                self.assertIn("<li><strong>Needs:</strong> <span>A</span></li>", listing)
                self.assertIn('<span class="yf-who"><strong>Passes to B</strong> </span>', listing)
                self.assertIn(
                    '<span class="yf-who"><strong>Receives from A</strong> ', listing
                ) if not blocks else None
                self.assertEqual(listing.count('class="yf-who"'), 2)

    def test_the_given_colon_separates_in_text_and_names(self):
        labels = Labels(colon=" =", uncertain="UNSURE")
        ports = (Port("a", PortSide.IN, "p", uncertain=True),)

        html = page(flow(ports=ports, labels=labels, trigger=("push",)))

        self.assertIn('aria-label="Value = p (UNSURE)"', html)
        self.assertIn('data-label="A passes to B = x"', html)
        self.assertIn('<p class="yf-note">possible = UNSURE</p>', html)
        self.assertIn("<strong>Trigger =</strong>", html)

    def test_value_without_a_kind_word_leaves_no_double_space(self):
        labels = Labels(said_value="a {kind} {value}")
        edges = (Edge("a", "b", (Value("x", Kind("k", "K")), Value("y  z", Kind("k", "K")))),)

        drawing = render(flow(edges=edges, labels=labels)).drawing

        self.assertIn('data-label="A passes to B: a x, a y  z"', drawing)

    def test_further_lines_of_a_port_detail_are_in_what_it_opens(self):
        detail = Detail("d", (Part("one"),), lines=((Part("two"),),))
        port = Port("a", PortSide.IN, "p", details=(detail,))

        drawing = render(flow(ports=(port,))).drawing

        self.assertIn(
            '<dd><span>one</span><span class="yf-under"><span>two</span></span></dd>', drawing
        )

    def test_steps_id_is_a_plain_name_used_once(self):
        steps = (Step("s"),)
        cases = (
            (Card("a", "A", steps=steps, steps_id="a b"), Card("b", "B")),
            (Card("a", "A", steps=steps, steps_id="q"), Card("b", "B", steps=steps, steps_id="q")),
            (Card("a", "A", steps=steps), Card("b", "B", steps=steps, steps_id="yf-steps-0")),
            (Card("a", "A", steps=steps), Card("b", "B", steps=steps, steps_id="yf-pop")),
        )

        for cards in cases:
            with self.subTest(cards[0].steps_id), self.assertRaises(ValueError):
                render(Flow(cards))

    def test_ids_of_conditions_cannot_be_those_of_another_card(self):
        tag = Tag("if", "", "x", expands=True)
        steps = (Step("s", tags=(tag,)),)
        cards = (
            Card("a", "A", steps=steps, steps_id="t"),
            Card("b", "B", steps=steps, steps_id="t-1-1"),
            Card("c", "C", steps=steps, steps_id="t-if-1-1"),
        )

        found = [a["id"] for _, a in Elements(render(Flow(cards)).drawing).found if "id" in a]

        self.assertEqual(len(found), len(set(found)))

    def test_trusted_address_skips_the_check_but_is_still_escaped(self):
        for address in ("//host/a", "file:///srv/a", "/my docs/a", 'x"><img>'):
            with self.subTest(address):
                part = Part("p", TrustedLink(address))
                card = Card("a", "A", href=TrustedLink(address), details=(Detail("d", (part,)),))

                rendered = render(Flow((card,)))

                links = [a["href"] for a in Elements(rendered.drawing).tags("a")]
                self.assertEqual(links, [address, address])
                self.assertNotIn("<img", rendered.drawing)

    def test_trusted_address_is_never_a_script(self):
        for address in ("javascript:alert(1)", " JavaScript:alert(1)", "java\tscript:alert(1)", ""):
            with self.subTest(address):
                card = Card("a", "A", href=TrustedLink(address))

                self.assertEqual(Elements(render(Flow((card,))).drawing).tags("a"), [])

    def test_stack_width_below_zero_is_refused(self):
        with self.assertRaises(ValueError):
            stylesheet(stack_at=-1)
        with self.assertRaises(ValueError):
            page(flow(), stack_at=-1)

    def test_page_hides_its_list_where_the_drawing_says_everything(self):
        def hidden(options=None, **given) -> list[str]:
            html = page(flow(), options=options, **given)
            return re.findall(
                r"^@media (.+?) \{ \.yf-page-list \{ display: none; \} \}$", html, re.M
            )

        kept = Options(print_drawing=True)
        window = Options(stack_by=StackBy.VIEWPORT)
        self.assertEqual(hidden(), ["(max-width: 752px)", "print"])
        self.assertEqual(hidden(stack_at=500), ["(max-width: 532px)", "print"])
        self.assertEqual(hidden(window, stack_at=500), ["(max-width: 500px)", "print"])
        self.assertEqual(hidden(kept), ["screen and (max-width: 752px)"])
        self.assertEqual(hidden(stack_at=1479), ["(max-width: 1511px)", "print"])
        self.assertEqual(hidden(stack_at=1480), ["all"])
        self.assertEqual(hidden(stack_at=2000), ["all"])
        self.assertEqual(hidden(kept, stack_at=2000), ["screen"])


class StyleHooksTest(unittest.TestCase):
    def hooked(self, hooks: bool) -> str:
        kind = Kind("file", "file passed on", "file")
        made = flow(
            edges=(Edge("a", "b", (Value("app.bin", kind),)),),
            ports=(Port("b", PortSide.IN, "seed", Kind("box", "Box", "box")),),
        )
        return render(made, prefix="g", options=Options(blocks=True, style_hooks=hooks)).drawing

    def test_nothing_is_marked_unless_asked(self):
        out = self.hooked(False)

        self.assertNotIn("<span data-icon", out)
        self.assertNotIn('yf-demo" data-icon', out)
        self.assertNotIn("data-row", out)

    def test_icons_of_parts_the_legend_sample_and_the_library_rows_are_marked(self):
        out = self.hooked(True)

        self.assertIn('<span class="yf-mark yf-demo" data-icon="file">', out)
        self.assertIn('<span data-icon="file">app.bin</span>', out)
        self.assertIn('<div data-row="name">', out)
        self.assertIn('<div data-row="card">', out)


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
