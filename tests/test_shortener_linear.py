import importlib
import unittest

from src import shortener
from src.hash_table import HashTable
from src.linear_probing import LinearProbingTable
from src.server import ShortenerHandler


class ShortenerBackendTests(unittest.TestCase):
    def setUp(self):
        importlib.reload(shortener)

    def test_hash_table_is_the_default_backend(self):
        self.assertEqual(shortener.table_type(), "hash")
        self.assertIsInstance(shortener._url_to_code, HashTable)

    def test_shortener_round_trip_with_both_backends(self):
        for backend, expected_type in (
            ("hash", HashTable),
            ("linear_probing", LinearProbingTable),
        ):
            with self.subTest(backend=backend):
                shortener.configure_table(backend, capacity=128)
                urls = (
                    "https://example.com/",
                    "https://example.org/path?query=value",
                )

                codes = [shortener.shorten(url) for url in urls]

                self.assertEqual(codes, ["0", "1"])
                self.assertEqual(shortener.shorten(urls[0]), codes[0])
                self.assertIsInstance(shortener._url_to_code, expected_type)
                for url, code in zip(urls, codes):
                    self.assertEqual(shortener.expand(code), url)

    def test_linear_probing_snapshot_contains_entries_at_their_slots(self):
        shortener.configure_table("linear_probing", capacity=8)
        url = "https://example.com/"
        code = shortener.shorten(url)

        capacity, slots = shortener.url_table_snapshot()

        self.assertEqual(capacity, 8)
        self.assertEqual(
            [entry for slot in slots for entry in slot],
            [(url, code)],
        )

    def test_linear_probing_table_page_shows_slots_and_probe_trace(self):
        shortener.configure_table("linear_probing", capacity=8)
        shortener.shorten("https://example.test/table-collision/a")
        shortener.shorten("https://example.test/table-collision/i")

        class HandlerStub:
            headers = {}
            _short_url = ShortenerHandler._short_url
            _hash_trace = staticmethod(ShortenerHandler._hash_trace)

        handler = HandlerStub()

        page = ShortenerHandler._table_page(handler)

        self.assertIn("<h1>Linear probing</h1>", page)
        self.assertIn("Slot ", page)
        self.assertIn("Horner hash and linear probe calculation", page)
        self.assertIn("probe 2:", page)


if __name__ == "__main__":
    unittest.main()
