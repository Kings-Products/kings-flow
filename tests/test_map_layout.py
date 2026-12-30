import unittest

from yaml2flow import Map, MapColumn, MapItem, MapLink, MapPlace, Part, Strength
from yaml2flow._map_layout import build_map_layout, default_places, wrapped


def column(key: str, *items, **changes) -> MapColumn:
    found = tuple(MapItem(item, item) if isinstance(item, str) else item for item in items)
    return MapColumn(key, key.title(), found, **changes)


def lines_of(map_: Map) -> dict:
    layout = build_map_layout(map_, "m")
    return {(line.link.source, line.link.target): line for line in layout.lines}


class MapLayoutTest(unittest.TestCase):
    def test_columns_take_the_places_of_their_number(self):
        for count, lefts in ((1, [72]), (2, [72, 738]), (3, [20, 427, 814])):
            with self.subTest(count):
                places = default_places(count)

                self.assertEqual([p.left for p in places], lefts)

    def test_more_columns_share_the_width_without_overlapping(self):
        places = default_places(5)

        ends = [p.left + p.width for p in places]
        self.assertTrue(all(end < p.left for end, p in zip(ends, places[1:], strict=False)))
        self.assertLessEqual(ends[-1], 1050.5)

    def test_shorter_column_is_spread_over_the_height_of_the_tallest(self):
        map_ = Map((column("a", "one"), column("b", "two", "three", "four")))

        layout = build_map_layout(map_, "m")

        tops = [[box.y for box in c.boxes] for c in layout.columns]
        self.assertEqual(tops, [[87.3], [45.0, 87.3, 129.6]])
        self.assertEqual(layout.height, 187.9)

    def test_height_grows_with_what_a_box_holds(self):
        items = (
            MapItem("plain", "plain"),
            MapItem("noted", "noted", note="from elsewhere"),
            MapItem("filed", "filed", files=(Part("a.md"),)),
            MapItem("detailed", "detailed", details=(("only if", "x"), ("then", ""))),
            MapItem("broken", "broken", lines=("one", "two")),
        )

        layout = build_map_layout(Map((column("a", *items),)), "m")

        heights = [box.height for box in layout.columns[0].boxes]
        self.assertEqual(heights, [34.3, 58.3, 61.3, 80.3, 54.6])

    def test_long_title_takes_more_lines(self):
        for title, lines in (("short", 1), ("code-documentation-code-reviewer", 2), ("a" * 50, 3)):
            with self.subTest(title):
                self.assertEqual(wrapped(title, 20), lines)

    def test_wide_letters_take_the_room_of_two(self):
        for title, lines in (("決" * 10, 1), ("決" * 11, 2), ("\uff57" * 25, 3), ("é" * 20, 1)):
            with self.subTest(title):
                self.assertEqual(wrapped(title, 20), lines)

    def test_column_without_items_is_not_drawn_but_keeps_the_places(self):
        map_ = Map((column("a", "one"), column("b")))

        layout = build_map_layout(map_, "m")

        self.assertEqual([c.key for c in layout.columns], ["a"])
        self.assertEqual(layout.columns[0].left, round(100 * 72 / 1070, 3))

    def test_line_between_columns_leaves_one_side_and_enters_the_other(self):
        map_ = Map(
            (column("a", "one"), column("b", "two")),
            (MapLink("one", "two"), MapLink("two", "one")),
        )

        found = lines_of(map_)

        self.assertTrue(found["one", "two"].path.startswith("M332 "))
        self.assertIn(" 735 ", found["one", "two"].path)
        self.assertTrue(found["two", "one"].path.startswith("M738 "))
        self.assertIn(" 335 ", found["two", "one"].path)

    def test_line_inside_a_column_leaves_it_to_the_side_of_its_bulge(self):
        for place, outside in ((0, lambda x: x < 72), (1, lambda x: x > 998)):
            with self.subTest(place):
                columns = [column("a"), column("b")]
                columns[place] = column("abc"[place], "one", "two")

                line = lines_of(Map(tuple(columns), (MapLink("one", "two"),)))["one", "two"]

                self.assertTrue(outside(float(line.x.split()[1])), line.x)

    def test_lone_column_arcs_as_far_as_its_ends_are_apart(self):
        items = [f"i{n}" for n in range(6)]
        map_ = Map((column("a", *items),), (MapLink("i0", "i1"), MapLink("i0", "i5")))

        found = lines_of(map_)

        near, far = (float(found["i0", other].x.split()[1]) for other in ("i1", "i5"))
        self.assertLess(332, near)
        self.assertLess(near, far)

    def test_lines_that_share_a_side_get_points_of_their_own(self):
        map_ = Map(
            (column("a", "one"), column("b", "two", "three")),
            (MapLink("one", "two"), MapLink("one", "three")),
        )

        found = lines_of(map_)

        offsets = [found["one", other].offsets.split()[0] for other in ("two", "three")]
        self.assertEqual(offsets, ["-3.0", "3.0"])

    def test_many_lines_on_one_side_stay_within_it(self):
        targets = [f"t{n}" for n in range(6)]
        map_ = Map(
            (column("a", "one"), column("b", *targets)),
            tuple(MapLink("one", target) for target in targets),
        )

        found = lines_of(map_)

        offsets = [float(found["one", t].offsets.split()[0]) for t in targets]
        self.assertEqual(offsets, [-10.0, -6.0, -2.0, 2.0, 6.0, 10.0])

    def test_both_ends_of_a_line_move_with_their_offsets(self):
        map_ = Map(
            (column("a", "one", "two"), column("b", "far")),
            (MapLink("one", "far"), MapLink("two", "far")),
        )

        found = lines_of(map_)

        ends = [found[source, "far"].path.split()[-1] for source in ("one", "two")]
        self.assertEqual(ends, ["80.3", "86.3"])

    def test_lines_inside_a_column_bulge_by_turns(self):
        place = MapPlace(72, 260, 24, 260, bulge=16)
        items = [f"i{n}" for n in range(6)]
        map_ = Map(
            (column("a", *items, place=place),),
            tuple(MapLink(f"i{n}", f"i{n + 3}") for n in range(3)),
        )

        found = lines_of(map_)

        out = [float(found[f"i{n}", f"i{n + 3}"].x.split()[1]) - 332 for n in range(3)]
        self.assertEqual(out, [16.0, 18.0, 20.0])

    def test_weak_lines_are_painted_first_with_no_tip(self):
        map_ = Map(
            (column("a", "one"), column("b", "two")),
            (MapLink("one", "two"), MapLink("two", "one", Strength.WEAK)),
        )

        lines = build_map_layout(map_, "m").lines

        self.assertEqual(
            [(line.ident, bool(line.tip)) for line in lines], [("m-1", False), ("m-0", True)]
        )

    def test_hidden_box_hides_its_lines_and_takes_no_room(self):
        hidden = MapItem("two", "two", hidden=True)
        map_ = Map((column("a", "one"), column("b", hidden)), (MapLink("one", "two"),))

        layout = build_map_layout(map_, "m")

        self.assertTrue(layout.lines[0].hidden)
        self.assertTrue(layout.columns[1].hidden)
        self.assertEqual(layout.height, 103.3)

    def test_given_place_is_used_and_the_id_of_a_line_stays_its_own(self):
        place = MapPlace(10, 100, 7.3, 73, widest=400)
        map_ = Map(
            (column("a", "one", place=place), column("b", "two")),
            (MapLink("one", "two", ident="mine"),),
        )

        layout = build_map_layout(map_, "m")

        found = layout.columns[0]
        self.assertEqual((found.left, found.narrow_left, found.widest), (0.935, 1.0, 400))
        self.assertEqual((layout.lines[0].ident, layout.lines[0].link.ident), ("m-0", "mine"))


if __name__ == "__main__":
    unittest.main()
