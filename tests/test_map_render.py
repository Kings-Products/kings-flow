import unittest

from support import Elements
from yaml2flow import (
    Flow,
    Map,
    MapColumn,
    MapItem,
    MapLabels,
    MapLink,
    MapOptions,
    Options,
    Part,
    Strength,
    Tone,
    page,
    render_map,
    stylesheet,
)

HOSTILE = '"><img src=x onerror=alert(1)></script></template>'
UNSAFE = "javascript:alert(1)"


def shop(**changes) -> Map:
    values = {
        "columns": (
            MapColumn("apps", "Apps", (MapItem("web", "Web", href="web.html"),)),
            MapColumn("services", "Services", (MapItem("pay", "Pay"), MapItem("log", "Log"))),
        ),
        "links": (MapLink("web", "pay"), MapLink("web", "log", Strength.WEAK)),
        "name": "Shop",
    }
    return Map(**{**values, **changes})


def hostile() -> Map:
    part = Part(HOSTILE, UNSAFE)
    item = MapItem(
        "a",
        HOSTILE,
        href=UNSAFE,
        tooltip=HOSTILE,
        note=HOSTILE,
        details=((HOSTILE, HOSTILE),),
        files=(part,),
        data={"text": HOSTILE},
    )
    return Map(
        columns=(MapColumn(HOSTILE, HOSTILE, (item, MapItem(HOSTILE, "b")), href=UNSAFE),),
        links=(
            MapLink("a", HOSTILE, label=HOSTILE, href=UNSAFE, said=((part,),)),
            MapLink(HOSTILE, "a", ident=HOSTILE),
        ),
        name=HOSTILE,
        description=HOSTILE,
        labels=MapLabels(*[HOSTILE] * len(MapLabels.__slots__)),
    )


class MapRenderTest(unittest.TestCase):
    def test_every_text_is_escaped_and_unsafe_addresses_are_not_links(self):
        html = page(hostile())

        self.assertNotIn("<img", html)
        self.assertEqual(html.count("</script>"), 1)
        self.assertEqual([a.get("href") for a in Elements(html).tags("a")], [])

    def test_boxes_and_lines_are_drawn_with_what_the_script_reads(self):
        found = Elements(str(render_map(shop(), prefix="m").drawing))

        nodes = found.classed("yf-node")
        self.assertEqual(
            [(n["data-node"], n["data-key"]) for n in nodes],
            [("0", "web"), ("1", "pay"), ("2", "log")],
        )
        weak, strong = found.classed("yf-wire")
        self.assertEqual(
            (weak["data-a"], weak["data-b"], "yf-weak" in weak["class"]), ("0", "2", True)
        )
        self.assertEqual(strong["aria-label"], "Web calls Pay: details")
        self.assertEqual(len(found.classed("yf-tip")), 1)

    def test_every_line_has_a_template_and_an_id_of_its_own(self):
        links = (MapLink("web", "pay", ident="m1"), MapLink("web", "log", href="log.html"))

        drawing = str(render_map(shop(links=links), prefix="m").drawing)

        found = Elements(drawing)
        self.assertEqual([t["id"] for t in found.tags("template")], ["m-0", "m-1"])
        wires = found.classed("yf-wire")
        self.assertEqual([w["data-w"] for w in wires], ["m-0", "m-1"])
        self.assertEqual([w.get("data-said") for w in wires], ["m1", None])
        self.assertIn('<a href="log.html">Web calls Log</a>', drawing)

    def test_what_a_box_may_hold_is_drawn(self):
        item = MapItem(
            "a",
            "A",
            code=True,
            icon="box",
            note="from far",
            details=(("only if", "x"),),
            files=(Part("one.md", "one.md", code=True), Part("two.md", code=True)),
            classes=("special",),
            tone=Tone.DASHED,
            data={"weak-only": "", "text": "a b"},
        )

        drawing = str(render_map(Map((MapColumn("c", "C", (item,)),))).drawing)

        node = Elements(drawing).classed("yf-node")[0]
        self.assertEqual(node["class"], "yf-node yf-tone-dashed special")
        self.assertEqual((node["data-weak-only"], node["data-text"]), ("", "a b"))
        for part in ("<code>A</code>", "from far", "only if <code>x</code>", "2 files"):
            self.assertIn(part, drawing)

    def test_a_box_with_lines_and_nothing_to_focus_is_focused_itself(self):
        columns = (
            MapColumn("a", "A", (MapItem("plain", "P"), MapItem("linked", "L", href="l.html"))),
            MapColumn("b", "B", (MapItem("filed", "F", files=(Part("x"),)), MapItem("alone", "N"))),
        )
        links = (MapLink("plain", "linked"), MapLink("plain", "filed"))

        drawing = str(render_map(Map(columns, links)).drawing)

        focused = [n["data-key"] for n in Elements(drawing).classed("yf-node") if "tabindex" in n]
        self.assertEqual(focused, ["plain"])

    def test_the_legend_and_its_button_come_with_weak_links(self):
        strong_only = shop(links=(MapLink("web", "pay"),))
        cases = {
            "weak": (shop(), MapOptions(), ["false"]),
            "shown": (shop(), MapOptions(show_weak=True), ["true"]),
            "off": (shop(), MapOptions(legend=False), []),
            "strong only": (strong_only, MapOptions(), []),
        }
        for name, (drawn, options, pressed) in cases.items():
            with self.subTest(name):
                drawing = str(render_map(drawn, options=options).drawing)

                buttons = [b for b in Elements(drawing).tags("button") if "data-yf-weak" in b]
                self.assertEqual([b["aria-pressed"] for b in buttons], pressed)
                self.assertEqual("yf-legend" in drawing, bool(pressed))

    def test_a_weak_sample_shows_without_the_script_when_weak_links_do(self):
        for show, hidden in ((False, True), (True, False)):
            with self.subTest(show):
                drawing = str(render_map(shop(), options=MapOptions(show_weak=show)).drawing)

                sample = Elements(drawing).classed("yf-drawn")[0]
                self.assertEqual("hidden" in sample, hidden)

    def test_the_legend_says_the_words_of_the_map(self):
        labels = MapLabels(strong_list="Usa", weak_list="Cita", show_weak="Mostrar")

        drawing = str(render_map(shop(labels=labels)).drawing)

        for word in ("Usa", "Cita", "Mostrar"):
            self.assertIn(word, drawing)

    def test_the_list_says_every_box_and_link(self):
        listing = str(render_map(shop()).listing)

        for part in ("Web", "Pay", "Log", "Calls", "Only mentions", "Apps"):
            self.assertIn(part, listing)

    def test_without_a_list_the_drawing_stays_at_any_width(self):
        rendered = render_map(shop(), options=MapOptions(listing=False, show_weak=True))

        root = Elements(str(rendered.drawing)).classed("yf-map")[0]
        self.assertEqual(str(rendered.listing), "")
        self.assertNotIn("data-listed", root)
        self.assertIn("yf-weak-shown", root["class"])

    def test_output_is_deterministic(self):
        self.assertEqual(page(shop()), page(shop()))

    def test_what_cannot_be_drawn_is_refused(self):
        def one(**item) -> Map:
            return Map((MapColumn("c", "C", (MapItem("a", "A", **item),)),))

        column = shop().columns[0]
        cases = {
            "prefix": lambda: render_map(shop(), prefix="a b"),
            "link": lambda: render_map(shop(links=(MapLink("web", "none"),))),
            "key": lambda: render_map(shop(columns=(column, column), links=())),
            "data name": lambda: render_map(one(data={"A b": ""})),
            "own data": lambda: render_map(one(data={"node": ""})),
            "library data": lambda: render_map(one(data={"yf-map": ""})),
            "ident": lambda: render_map(
                shop(links=(MapLink("web", "pay", ident="m-0"),)), prefix="m"
            ),
            "class": lambda: render_map(
                Map((MapColumn("c", "C", (MapItem("a", "A", classes=('"',)),)),))
            ),
            "icon": lambda: render_map(
                Map((MapColumn("c", "C", (MapItem("a", "A", icon="none"),)),))
            ),
        }
        for name, draw in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                draw()

    def test_a_page_takes_the_options_of_what_it_draws(self):
        for drawn, options in ((shop(), Options()), (Flow(()), MapOptions())):
            with self.subTest(type(drawn).__name__), self.assertRaises(TypeError):
                page(drawn, options=options)

    def test_the_sheet_turns_to_the_list_at_the_width_asked(self):
        sheet = stylesheet(list_at=800)

        self.assertIn("@media print, (max-width: 800px)", sheet)
        with self.assertRaises(ValueError):
            stylesheet(list_at=-1)


if __name__ == "__main__":
    unittest.main()
