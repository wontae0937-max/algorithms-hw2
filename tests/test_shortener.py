import importlib
import unittest

from src import shortener

class ShortenerTests(unittest.TestCase):
    def setUp(self):
        # The module-level API keeps in-memory state; reload it for test isolation.
        importlib.reload(shortener)

    def test_first_url_receives_code_zero(self):
        code = shortener.shorten("https://example.com/")

        self.assertEqual(code, "0")
        self.assertEqual(shortener.expand(code), "https://example.com/")

    def test_duplicate_url_reuses_code_without_consuming_an_id(self):
        url = "https://example.com/path?query=value#section"

        first_code = shortener.shorten(url)
        repeated_code = shortener.shorten(url)
        next_code = shortener.shorten("http://example.org/another")

        self.assertEqual(first_code, "0")
        self.assertEqual(repeated_code, first_code)
        self.assertEqual(next_code, "1")

    def test_distinct_urls_receive_distinct_codes_and_expand_exactly(self):
        urls = (
            "http://example.com/a",
            "https://example.com/a",
            "https://example.com/a?b=1#c",
        )

        codes = [shortener.shorten(url) for url in urls]

        self.assertEqual(codes, ["0", "1", "2"])
        for url, code in zip(urls, codes):
            with self.subTest(url=url):
                self.assertEqual(shortener.expand(code), url)

    def test_invalid_urls_are_rejected(self):
        invalid_urls = (
            "ftp://example.com/",
            "http:///missing-host",
            "https://exa mple.com/",
            "https://example.com:invalid/",
            "https://example.com/\npath",
        )
        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    shortener.shorten(url)

    def test_url_over_2048_characters_is_rejected(self):
        url = "https://example.com/" + "a" * 2030
        self.assertGreater(len(url), 2048)

        with self.assertRaises(ValueError):
            shortener.shorten(url)

    def test_url_of_exactly_2048_characters_is_accepted(self):
        url = "https://example.com/" + "a" * 2028
        self.assertEqual(len(url), 2048)

        code = shortener.shorten(url)
        self.assertEqual(shortener.expand(code), url)

    def test_invalid_base62_codes_are_rejected(self):
        for code in ("", "?", "a!"):
            with self.subTest(code=code):
                with self.assertRaises(ValueError):
                    shortener.expand(code)

    def test_unknown_and_noncanonical_codes_raise_key_error(self):
        for code in ("z", "00"):
            with self.subTest(code=code):
                with self.assertRaises(KeyError):
                    shortener.expand(code)

if __name__ == "__main__":
    unittest.main()
