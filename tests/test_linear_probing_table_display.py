import http.client
import sys
import threading
import unittest
from http.server import HTTPServer
from unittest.mock import patch
from urllib.parse import urlencode

from src import server, shortener
from src.linear_probing import LinearProbingTable


class LinearProbingTableDisplayTests(unittest.TestCase):
    def setUp(self):
        shortener.configure_table("linear_probing", capacity=8)
        self.httpd = HTTPServer(("127.0.0.1", 0), server.ShortenerHandler)
        self.thread = threading.Thread(target=self.httpd.serve_forever)
        self.thread.start()

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join()
        shortener.configure_table("hash")

    def request(self, method, path, body=None):
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.httpd.server_port, timeout=2
        )
        headers = {}
        if body is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        result = response.status, response.read().decode("utf-8")
        connection.close()
        return result

    def post_url(self, url):
        return self.request("POST", "/shorten", urlencode({"url": url}))

    def test_table_page_shows_every_slot_and_full_collision_path(self):
        urls = (
            "https://example.test/collision/a",
            "https://example.test/collision/i",
            "https://example.test/collision/q",
        )
        for url in urls:
            self.assertEqual(self.post_url(url)[0], 200)

        capacity, buckets = shortener.url_table_snapshot()
        home = shortener._url_to_code._index(urls[0])
        first = home
        second = (home + 1) % capacity
        stored = (home + 2) % capacity
        status, page = self.request("GET", "/table")

        self.assertEqual(status, 200)
        for slot in range(capacity):
            with self.subTest(slot=slot):
                self.assertIn(f"<h2>Slot {slot}</h2>", page)
        self.assertEqual(page.count('class="empty">Empty</p>'), capacity - 3)
        self.assertIn(
            f"경로: 해시 {home} → {first}(사용 중) → "
            f"{second}(사용 중) → {stored}(저장)",
            page,
        )
        self.assertEqual(sum(bool(entries) for entries in buckets), 3)

    def test_full_linear_table_returns_400_with_korean_message(self):
        shortener.configure_table("linear_probing", capacity=1)

        self.assertEqual(self.post_url("https://example.test/first")[0], 200)
        status, body = self.post_url("https://example.test/second")

        self.assertEqual(status, 400)
        self.assertIn("테이블이 가득 찼습니다", body)

    def test_server_uses_eight_slots_by_default_and_accepts_capacity_option(self):
        class ServerStub:
            server_address = ("127.0.0.1", 8000)

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return None

            def serve_forever(self):
                return None

        for arguments, expected_capacity in (
            (["--table-type", "linear_probing"], 8),
            (
                [
                    "--table-type",
                    "linear_probing",
                    "--linear-capacity",
                    "13",
                ],
                13,
            ),
        ):
            with self.subTest(arguments=arguments):
                with (
                    patch.object(server, "HTTPServer", return_value=ServerStub()),
                    patch.object(sys, "argv", ["server.py", *arguments]),
                ):
                    server.main()

                self.assertIsInstance(
                    shortener._url_to_code,
                    LinearProbingTable,
                )
                self.assertEqual(shortener._url_to_code.capacity, expected_capacity)


if __name__ == "__main__":
    unittest.main()
