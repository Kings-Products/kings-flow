import unittest
from itertools import pairwise

from kings_flow import (
    FILE,
    Card,
    Edge,
    Flow,
    HeadLine,
    Kind,
    LineStyle,
    Port,
    PortSide,
    Tag,
    Tone,
    Value,
)
from kings_flow._layout import LegendKind, build_layout


def cards(*keys):
    return tuple(Card(key, key.upper()) for key in keys)


def laid(flow):
    return build_layout(flow, 212, 300, 360)


def links(node):
    return node.needs + node.receives + node.passes


def columns(layout):
    return [[n.card.key for n in column] for column in layout.columns]


class LayoutTest(unittest.TestCase):
    def test_card_goes_after_the_deepest_card_it_needs(self):
        flow = Flow(cards("a", "b", "c"), (Edge("a", "b"), Edge("b", "c"), Edge("a", "c")))

        layout = laid(flow)

        self.assertEqual(columns(layout), [["a"], ["b"], ["c"]])

    def test_edge_that_closes_a_cycle_does_not_break_the_columns(self):
        flow = Flow(cards("a", "b"), (Edge("a", "b"), Edge("b", "a")))

        layout = laid(flow)

        self.assertEqual(len(layout.lines), 1)

    def test_long_chain_needs_no_recursion(self):
        keys = [f"c{n}" for n in range(3000)]
        flow = Flow(cards(*keys), tuple(Edge(a, b) for a, b in pairwise(keys)))

        layout = laid(flow)

        self.assertEqual(len(layout.columns), 3000)

    def test_edge_to_an_unknown_card_is_ignored(self):
        flow = Flow(cards("a"), (Edge("a", "z"),), (Port("z", PortSide.IN, "x"),))

        layout = laid(flow)

        self.assertEqual((layout.lines, layout.entries), ((), ()))

    def test_two_edges_between_two_cards_are_one_with_both_values(self):
        flow = Flow(cards("a", "b"), (Edge("a", "b", ("x",)), Edge("a", "b", ("y",))))

        layout = laid(flow)

        self.assertEqual([v.text for v in layout.lines[0].values], ["x", "y"])

    def test_dotted_edge_is_a_shortcut_when_other_edges_order_the_cards(self):
        shortcut = Edge("a", "c", line=LineStyle.DOTTED)
        flow = Flow(cards("a", "b", "c"), (shortcut, Edge("a", "b"), Edge("b", "c")))

        layout = laid(flow)

        self.assertEqual(columns(layout), [["a"], ["b"], ["c"]])
        self.assertEqual(
            [(d.label, d.parts[0].text) for d in layout.nodes[2].needs],
            [("Needs", "B"), ("Also after", "A")],
        )

    def test_dotted_edge_places_a_card_that_nothing_else_orders(self):
        flow = Flow(cards("a", "b"), (Edge("a", "b", line=LineStyle.DOTTED),))

        layout = laid(flow)

        self.assertEqual(columns(layout), [["a"], ["b"]])
        self.assertEqual(links(layout.nodes[1])[0].label, "Also after")

    def test_dotted_edge_back_to_an_earlier_card_moves_nothing(self):
        flow = Flow(cards("a", "b"), (Edge("b", "a", line=LineStyle.DOTTED), Edge("a", "b")))

        layout = laid(flow)

        self.assertEqual(columns(layout), [["a"], ["b"]])

    def test_edge_notes_and_dashed_and_cycle_edges_are_said_in_words(self):
        flow = Flow(
            cards("a", "b"),
            (Edge("a", "b", line=LineStyle.DASHED, note="why"), Edge("b", "b")),
        )

        layout = laid(flow)

        said = [(d.label, d.parts[0].text) for node in layout.nodes for d in links(node)]
        self.assertIn(("Note from A", "why"), said)
        self.assertIn(("Needs", "A (another path), B (closes a cycle)"), said)
        self.assertEqual(layout.lines[0].marker.icon, "note")

    def test_merged_edges_keep_the_strongest_line_and_every_note(self):
        flow = Flow(
            cards("a", "b"),
            (
                Edge("a", "b", line=LineStyle.DOTTED, note="one", uncertain=True),
                Edge("a", "b", note="two"),
            ),
        )

        edge = laid(flow).lines[0].edge

        self.assertEqual(
            (edge.line, edge.note, edge.uncertain), (LineStyle.SOLID, "one two", False)
        )

    def test_values_given_as_one_text_are_refused(self):
        self.assertRaises(TypeError, Edge, "a", "b", "orders")

    def test_two_cards_with_one_key_are_refused(self):
        flow = Flow(cards("a", "a"))

        self.assertRaises(ValueError, laid, flow)

    def test_links_say_what_a_card_needs_receives_and_passes_on(self):
        flow = Flow(cards("a", "b"), (Edge("a", "b", ("x", "y")),))

        nodes = laid(flow).nodes

        self.assertEqual(
            [(d.label, d.parts[0].text) for d in links(nodes[0])], [("Passes to B", "x, y")]
        )
        self.assertEqual([d.label for d in links(nodes[1])], ["Needs", "Receives from A"])

    def test_uncertain_edge_and_port_are_marked_in_words(self):
        flow = Flow(
            cards("a", "b"),
            (Edge("a", "b", ("x",), uncertain=True),),
            (Port("a", PortSide.OUT, "log", uncertain=True),),
        )

        layout = laid(flow)

        self.assertEqual([d.mark for d in links(layout.nodes[0])], ["possible", "possible"])

    def test_uncertain_edge_that_passes_nothing_is_marked_where_it_is_needed(self):
        flow = Flow(cards("a", "b"), (Edge("a", "b", uncertain=True),))

        said = links(laid(flow).nodes[1])

        self.assertEqual(said[0].parts[0].text, "A (possible)")

    def test_marker_takes_the_large_kind_when_one_value_has_it(self):
        flow = Flow(cards("a", "b"), (Edge("a", "b", ("x", Value("f.zip", FILE))),))

        layout = laid(flow)

        self.assertEqual(layout.lines[0].marker, FILE)

    def test_width_follows_the_longest_title_within_limits(self):
        short, long, alone = Flow(cards("a", "b")), Flow(cards("a" * 80, "b")), Flow(cards("a"))

        widths = [laid(flow).width for flow in (short, long, alone)]

        self.assertEqual(widths, [212, 300, 360])


class LegendTest(unittest.TestCase):
    def test_tags_with_one_legend_are_one_entry_showing_its_sample(self):
        tags = (Tag("matrix: os", "matrix axes", sample="matrix"), Tag("matrix: py", "matrix axes"))
        flow = Flow((Card("a", "A", tags=tags),))

        legend = laid(flow).legend

        self.assertEqual([(i.label, i.text) for i in legend], [("matrix axes", "matrix")])

    def test_legend_has_nothing_that_is_not_drawn(self):
        flow = Flow(cards("a", "b"))

        legend = laid(flow).legend

        self.assertEqual(legend, ())

    def test_legend_lists_what_is_drawn_once_and_in_order(self):
        kind = Kind("site", "Web site", "globe")
        line = HeadLine("linux", "box", Tone.AMBER, legend="Linux")
        flow = Flow(
            (
                Card("a", "A", line=line, tags=(Tag("if", "has a condition"),)),
                Card("b", "B", line=line),
                Card("c", "C"),
            ),
            (
                Edge("a", "b", ("x",)),
                Edge("b", "c", line=LineStyle.DASHED),
                Edge("a", "c", line=LineStyle.DOTTED, uncertain=True),
            ),
            (Port("a", PortSide.IN, "s", kind), Port("c", PortSide.OUT, "t", kind)),
        )

        legend = [(item.kind, item.label) for item in laid(flow).legend]

        self.assertEqual(
            legend,
            [
                (LegendKind.SWATCH, "Linux"),
                (LegendKind.TAG, "has a condition"),
                (LegendKind.LINE, "comes after"),
                (LegendKind.LINE, "passed on past a card in between"),
                (LegendKind.LINE, "another path"),
                (LegendKind.VALUE, "value passed on"),
                (LegendKind.LINE, "comes from outside"),
                (LegendKind.LINE, "leaves the flow"),
                (LegendKind.KIND, "Web site"),
                (LegendKind.UNCERTAIN, "only a possibility"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
