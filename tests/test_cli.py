import contextlib
import io
import unittest

from kings_flow.cli import main
from support import FolderCase


class CliTest(FolderCase):
    def run_cli(self, *args) -> tuple[int, str]:
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors), contextlib.redirect_stdout(io.StringIO()):
            try:
                code = main([str(a) for a in args])
            except SystemExit as stop:
                code = stop.code
        return code, errors.getvalue()

    def test_build_writes_one_page(self):
        source, output = self.write("name: Orders\ncards: {a: }"), self.folder / "o.html"

        code, _ = self.run_cli("build", source, "-o", output)

        self.assertEqual(code, 0)
        self.assertIn("<h1>Orders</h1>", output.read_text(encoding="utf-8"))

    def test_bad_file_exits_with_2_and_writes_nothing(self):
        source, output = self.write("cards: {a: {x: 1}}"), self.folder / "o.html"

        code, errors = self.run_cli("build", source, "-o", output)

        self.assertEqual((code, output.exists()), (2, False))
        self.assertIn("flow.yml: cards.a: unknown key 'x'", errors)

    def test_usage_error_exits_with_2(self):
        for args in ((), ("build",), ("build", "a.yml"), ("draw",)):
            with self.subTest(args):
                self.assertEqual(self.run_cli(*args)[0], 2)

    def test_output_never_overwrites_the_flow_file(self):
        source = self.write("cards: {a: }")

        code, _ = self.run_cli("build", source, "-o", source)

        self.assertEqual((code, source.read_text()), (2, "cards: {a: }"))

    def test_output_that_cannot_be_written_exits_with_1(self):
        source = self.write("cards: {a: }")

        code, errors = self.run_cli("build", source, "-o", self.folder / "no" / "o.html")

        self.assertEqual(code, 1)
        self.assertIn("kings-flow:", errors)


if __name__ == "__main__":
    unittest.main()
