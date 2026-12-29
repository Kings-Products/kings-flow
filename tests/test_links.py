import unittest

from kings_flow._links import safe_href


class SafeHrefTest(unittest.TestCase):
    def test_web_relative_and_fragment_addresses_are_kept(self):
        for address in (
            "https://a.example/x",
            "http://a.example",
            "docs/a.html",
            "../a",
            "/a",
            "#top",
            "?q=1",
        ):
            with self.subTest(address):
                self.assertEqual(safe_href(address), address)

    def test_any_other_address_is_refused(self):
        for address in (
            "javascript:alert(1)",
            "JAVASCRIPT:alert(1)",
            "java\tscript:alert(1)",
            " javascript:alert(1)",
            "data:text/html,x",
            "file:///etc/passwd",
            "mailto:a@example.com",
            "//evil.example",
            "///evil.example",
            "\\\\evil.example",
            "https:evil",
            "http://[",
            "",
            None,
        ):
            with self.subTest(address):
                self.assertIsNone(safe_href(address))


if __name__ == "__main__":
    unittest.main()
