import html
import http.client
import re
import threading
import unittest
from http.server import HTTPServer
from urllib.parse import urlencode, urlsplit

from src.server import ShortenerHandler


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(("127.0.0.1", 0), ShortenerHandler)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection(
            "127.0.0.1", self.server.server_port, timeout=2
        )
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        status = response.status
        response_headers = response.headers
        content = response.read().decode("utf-8")
        connection.close()
        return status, response_headers, content

    def post_url(self, url, headers=None):
        request_headers = {"Content-Type": "application/x-www-form-urlencoded"}
        request_headers.update(headers or {})
        return self.request(
            "POST",
            "/shorten",
            body=urlencode({"url": url}),
            headers=request_headers,
        )

    def test_home_form_and_short_link_redirect(self):
        status, _, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn('action="/shorten"', body)
        self.assertIn('name="url"', body)

        url = "https://example.test/landing?first=1&second=<script>"
        status, _, body = self.post_url(url)
        self.assertEqual(status, 200)
        self.assertIn(html.escape(url), body)
        match = re.search(r'class="short-link" href="([^"]+)"', body)
        self.assertIsNotNone(match)
        short_path = urlsplit(match.group(1)).path

        status, headers, _ = self.request("GET", short_path)
        self.assertEqual(status, 302)
        self.assertEqual(headers.get("Location"), url)

    def test_missing_and_invalid_urls_return_helpful_bad_request(self):
        status, _, body = self.request(
            "POST",
            "/shorten",
            body="",
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        self.assertEqual(status, 400)
        self.assertIn("Enter a URL", body)

        status, _, body = self.post_url("ftp://example.test/")
        self.assertEqual(status, 400)
        self.assertIn("HTTP or HTTPS", body)

    def test_forwarded_host_and_protocol_are_used_for_short_link(self):
        status, _, body = self.post_url(
            "https://example.test/proxy",
            {
                "X-Forwarded-Host": "short.example.test",
                "X-Forwarded-Proto": "https",
            },
        )
        self.assertEqual(status, 200)
        self.assertRegex(
            body,
            r'href="https://short\.example\.test/[0-9a-zA-Z]+"',
        )

    def test_table_shows_chains_nodes_and_expandable_horner_steps(self):
        urls = (
            "https://example.test/table-collision/a",
            "https://example.test/table-collision/i",
        )
        for url in urls:
            status, _, _ = self.post_url(url)
            self.assertEqual(status, 200)

        status, _, body = self.request("GET", "/table")
        self.assertEqual(status, 200)
        self.assertIn("Bucket 0", body)
        for url in urls:
            self.assertIn(html.escape(url), body)
        self.assertIn("URL key", body)
        self.assertIn("Short code", body)
        self.assertIn("Short link", body)
        self.assertIn("&rarr;", body)
        self.assertIn("<details>", body)
        self.assertIn("ord(", body)
        self.assertIn("class=\"hash-trace\"", body)

    def test_fixed_shorten_path_is_not_treated_as_a_code(self):
        status, _, _ = self.request("GET", "/shorten")
        self.assertEqual(status, 404)

    def test_unknown_short_code_returns_not_found(self):
        status, _, _ = self.request("GET", "/z")
        self.assertEqual(status, 404)

    def test_maximum_length_unicode_url_can_be_submitted(self):
        prefix = "https://example.test/"
        url = prefix + "é" * (2048 - len(prefix))

        status, _, body = self.post_url(url)

        self.assertEqual(status, 200)
        self.assertIn(html.escape(url), body)


if __name__ == "__main__":
    unittest.main()
