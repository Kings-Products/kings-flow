import os
import unittest
from pathlib import Path

from support import FolderCase
from yaml2flow import FlowError, LineStyle, PortSide, Tone, read_flow
from yaml2flow._reader import MAX_FILE_BYTES

EXAMPLES = Path(__file__).parent.parent / "examples"


class ReaderTest(FolderCase):
    def error(self, text: str) -> str:
        path = self.write(text)

        with self.assertRaises(FlowError) as caught:
            read_flow(path)

        self.assertIn(str(path), str(caught.exception))
        return str(caught.exception)

    def test_examples_are_read(self):
        found = [read_flow(path) for path in sorted(EXAMPLES.glob("*.yml"))]

        self.assertEqual(
            [f.name for f in found], ["Build and release", "Morning brief", "Online order"]
        )

    def test_scalars_stay_as_written(self):
        path = self.write("""
            cards:
              a: {name: 1.10, optional: {default: off}, steps: [007]}
        """)

        card = read_flow(path).cards[0]

        self.assertEqual((card.title, card.steps[0].text), ("1.10", "007"))
        self.assertEqual(card.details[0].parts[0].text, "off")

    def test_passes_reaches_every_dependent_or_the_named_one(self):
        path = self.write("""
            cards:
              a: {passes: all}
              b: {needs: a, passes: {c: {text: f.zip, kind: file}}}
              c: {needs: [a, b]}
        """)

        edges = read_flow(path).edges

        self.assertEqual(
            {(e.source, e.target): [v.text for v in e.values] for e in edges},
            {("a", "b"): ["all"], ("a", "c"): ["all"], ("b", "c"): ["f.zip"]},
        )

    def test_one_value_written_as_a_mapping_goes_to_every_dependent(self):
        path = self.write("""
            cards:
              a: {passes: {text: f.zip, kind: file}}
              b: {needs: a}
        """)

        edge = read_flow(path).edges[0]

        self.assertEqual(edge.values[0].kind.key, "file")

    def test_generic_parts_are_read(self):
        flow = read_flow(EXAMPLES / "build-and-release.yml")

        self.assertEqual(flow.cards[0].line.tone, Tone.AMBER)
        self.assertIn(LineStyle.DOTTED, {e.line for e in flow.edges})
        self.assertTrue(any(e.uncertain for e in flow.edges))
        self.assertEqual({p.side for p in flow.ports}, {PortSide.IN, PortSide.OUT})
        self.assertEqual(flow.labels.after, "needs")

    def test_labels_for_callers_of_the_package_cannot_be_set_by_a_file(self):
        for key in (
            "colon",
            "uncertain_note",
            "said_value",
            "view_name",
            "drawing_name",
            "scroll_hint",
        ):
            with self.subTest(key):
                path = self.write(f"labels: {{{key}: x}}\ncards: {{a: }}")

                with self.assertRaisesRegex(FlowError, f"labels: unknown key '{key}'"):
                    read_flow(path)

    def test_errors_name_the_key(self):
        cases = {
            "name: x": "cards: required",
            "cards: {a: {colour: red}}": "cards.a: unknown key 'colour'",
            "cards: {a: {automation: x}}": "unknown key 'automation'",
            "cards: {a: {needs: z}}": "cards.a.needs: 'z' is not a card",
            "cards: {a: {needs: b}, b: {needs: a}}": "makes a cycle",
            "cards: {a: {passes: x}}": "cards.a.passes: no card needs this one",
            "cards: {a: {passes: {b: x}}, b: }": "'b' is not a card that needs this one",
            "cards: {a: {href: 'javascript:alert(1)'}}": "cards.a.href: must be an http(s)",
            "cards: {a: {steps: [{uses: x}]}}": "cards.a.steps[1].name: required",
            "cards: {a: {line: {text: x, icon: nope}}}": "cards.a.line.icon: must be one of",
            "cards: {a: {line: {text: x, tone: pink}}}": "cards.a.line.tone: must be one of",
            "cards: {a: {open: maybe}}": "cards.a.open: must be true or false",
            "cards: {a: {name: [x]}}": "cards.a.name: is not a text",
            "cards: {a: {enters: [{kind: file}]}}": "cards.a.enters[1].name: required",
            "labels: {nope: x}\ncards: {a: }": "labels: unknown key 'nope'",
            "cards: {a: , b: {needs: [a, z]}}": "cards.b.needs[2]: 'z' is not a card",
            "cards: {a: {tags: [ok, {text: x, legend: [y]}]}}": "cards.a.tags[2].legend",
            'cards: {"a\\e[31m": {bad: 1}}': "cards.a\\x1b[31m: unknown key",
            "cards: {a: {passes: {text: x}}, text: {needs: a}}": "put the value",
            "cards: {a: {href: x, steps: [s]}}": "only a card without steps can be a link",
            "cards: {a: {passes: {text: f, kidn: file}}, b: {needs: a}}": "unknown key 'kidn'",
            'cards: {a: {name: "x\\0y"}}': "cards.a.name: holds a NUL character",
            "cards: {a: , b: {needs: [a, a]}}": "'a' is listed twice",
        }
        for text, expected in cases.items():
            with self.subTest(text):
                self.assertIn(expected, self.error(text))

    def test_passes_is_read_by_its_shape_when_cards_are_named_like_value_keys(self):
        flow = read_flow(
            self.write(
                "cards: {a: {passes: {note: x, text: [y]}}, note: {needs: a}, text: {needs: a}}"
            )
        )

        self.assertEqual(
            [(e.target, e.values[0].text) for e in flow.edges], [("note", "x"), ("text", "y")]
        )

    def test_text_counts_once_for_each_card_it_reaches(self):
        value = "x" * 900
        targets = "\n".join(f"  t{n}: {{needs: [s]}}" for n in range(30))
        sources = ", ".join([value] * 10)

        message = self.error(f"cards:\n  s: {{passes: [{sources}]}}\n{targets}\n")

        self.assertIn("each card a value reaches", message)

    def test_bad_yaml_is_an_error(self):
        cases = {
            "cards: [": "invalid YAML",
            "cards: {a: }\ncards: {b: }": "written twice",
            "- a": "not a YAML mapping",
            "cards: !!python/object/apply:os.system [x]": "invalid YAML",
            "cards: " + "[" * 100 + "]" * 100: "nested too deeply",
        }
        for text, expected in cases.items():
            with self.subTest(text[:40]):
                self.assertIn(expected, self.error(text))

    def test_limits_are_enforced(self):
        cases = {
            "x" * (MAX_FILE_BYTES + 1): "larger than",
            "cards: {" + ", ".join(f"c{n}: " for n in range(41)) + "}": "more than 40 cards",
            "cards: {a: {steps: [" + "x, " * 41 + "]}}": "more than 40 steps",
            "cards: {a: {needs: [" + "a, " * 21 + "]}}": "more than 20 entries",
            "cards: {a: {description: " + "x" * 1001 + "}}": "longer than 1000",
            "cards: {a: {name: " + "x" * 121 + "}}": "longer than 120",
        }
        for text, expected in cases.items():
            with self.subTest(expected):
                self.assertIn(expected, self.error(text))

    def test_aliases_count_each_time_they_are_used(self):
        steps = ", ".join(["*t"] * 40)
        cards = "\n".join(f"  c{n}: {{steps: *s}}" for n in range(1, 40))

        message = self.error(
            f"cards:\n  c0: {{description: &t {'x' * 900}, steps: &s [{steps}]}}\n{cards}\n"
        )

        self.assertIn("counting each alias use", message)

    def test_a_device_is_refused_without_being_read(self):
        with self.assertRaisesRegex(FlowError, "not a regular file"):
            read_flow(os.devnull)

    def test_a_number_written_with_a_tag_stays_text(self):
        flow = read_flow(self.write("cards: {a: {name: !!int '0x1F', note: !!float '1e3'}}"))

        self.assertEqual(
            (flow.cards[0].title, flow.cards[0].details[0].parts[0].text), ("0x1F", "1e3")
        )

    def test_missing_file_and_folder_are_errors(self):
        for path in (self.folder / "nope.yml", self.folder):
            with self.subTest(path), self.assertRaises(FlowError):
                read_flow(path)


if __name__ == "__main__":
    unittest.main()
