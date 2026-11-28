"""HTTP interface for the in-memory URL shortener."""

import argparse
import html
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.shortener import (
    configure_table,
    expand,
    shorten,
    table_type,
    url_table_snapshot,
)


_MAX_FORM_BYTES = 32768


def _layout(content: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>URL Shortener</title>
  <style>
    body {{ font-family: sans-serif; line-height: 1.5; margin: 2rem auto; max-width: 70rem; padding: 0 1rem; }}
    nav {{ display: flex; gap: 1rem; margin-bottom: 2rem; }}
    input[type=url] {{ box-sizing: border-box; max-width: 42rem; padding: .6rem; width: 100%; }}
    button {{ cursor: pointer; margin-top: .75rem; padding: .6rem 1rem; }}
    .bucket {{ border: 1px solid #bbb; margin: 1rem 0; padding: 1rem; }}
    .chain {{ align-items: stretch; display: flex; gap: .5rem; overflow-x: auto; }}
    .node {{ border: 1px solid #8a9; border-radius: .4rem; min-width: 16rem; padding: .75rem; }}
    .node code, .node a {{ overflow-wrap: anywhere; }}
    .node-label {{ display: block; font-weight: bold; margin-top: .35rem; }}
    .arrow {{ align-self: center; font-size: 1.5rem; }}
    .hash-trace {{ overflow-wrap: anywhere; white-space: pre-wrap; }}
    .error {{ color: #a00; }}
  </style>
</head>
<body>
  <nav><a href="/">Shorten a URL</a><a href="/table">Hash table</a></nav>
  <main>{content}</main>
</body>
</html>
"""


class ShortenerHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        try:
            path = urlsplit(self.path).path
        except ValueError:
            self._send_not_found()
            return

        if path == "/":
            content = (
                "<h1>URL shortener</h1>"
                '<form method="post" action="/shorten">'
                '<label for="url">URL to shorten</label><br>'
                '<input id="url" name="url" type="url" maxlength="2048" '
                'required placeholder="https://example.com/">'
                '<br><button type="submit">Shorten</button></form>'
            )
            self._send_html(200, _layout(content))
            return

        if path == "/table":
            self._send_html(200, _layout(self._table_page()))
            return

        if path == "/shorten":
            self._send_not_found()
            return

        if not path.startswith("/") or path.count("/") != 1 or len(path) == 1:
            self._send_not_found()
            return

        code = path[1:]
        try:
            target_url = expand(code)
        except (KeyError, ValueError):
            self._send_not_found()
            return

        self.send_response(302)
        self.send_header("Location", target_url)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self) -> None:
        try:
            path = urlsplit(self.path).path
        except ValueError:
            self._send_not_found()
            return

        if path != "/shorten":
            self._send_not_found()
            return

        content_length = self.headers.get("Content-Length")
        try:
            body_length = int(content_length) if content_length is not None else -1
        except ValueError:
            self._send_error(400, "The form request has an invalid content length.")
            return

        if body_length < 0:
            self._send_error(400, "The form request is missing its content length.")
            return
        if body_length > _MAX_FORM_BYTES:
            self._send_error(413, "The form request is too large.")
            return

        try:
            body = self.rfile.read(body_length).decode("utf-8")
            fields = parse_qsl(
                body,
                keep_blank_values=True,
                max_num_fields=16,
                encoding="utf-8",
                errors="strict",
            )
        except (UnicodeDecodeError, ValueError):
            self._send_error(400, "The form data could not be read.")
            return

        url = next((value for name, value in fields if name == "url"), None)
        if url is None:
            self._send_error(400, "Enter a URL in the form before shortening it.")
            return

        try:
            code = shorten(url)
        except ValueError as error:
            self._send_error(400, str(error))
            return
        except OverflowError:
            self._send_error(400, "테이블이 가득 찼습니다")
            return

        short_url = self._short_url(code)
        content = (
            "<h1>Your short link</h1>"
            f"<p><strong>Original URL:</strong> <code>{html.escape(url)}</code></p>"
            f'<p><a class="short-link" href="{html.escape(short_url, quote=True)}">'
            f"{html.escape(short_url)}</a></p>"
            '<p><a href="/">Shorten another URL</a></p>'
        )
        self._send_html(200, _layout(content))

    def _short_url(self, code: str) -> str:
        host = self.headers.get("X-Forwarded-Host") or self.headers.get("Host")
        if not host:
            return f"/{code}"
        protocol = self.headers.get("X-Forwarded-Proto") or "http"
        return f"{protocol}://{host}/{code}"

    def _table_page(self) -> str:
        capacity, buckets = url_table_snapshot()
        linear_probing = table_type() == "linear_probing"
        section_name = "Slot" if linear_probing else "Bucket"
        sections = [
            f"<h1>{'Linear probing' if linear_probing else 'Hash table'}</h1>"
            f"<p>Capacity: {capacity}</p>"
        ]
        for bucket_index, entries in enumerate(buckets):
            sections.append(
                f'<section class="bucket"><h2>{section_name} {bucket_index}</h2>'
            )
            if not entries:
                sections.append('<p class="empty">Empty</p></section>')
                continue

            if not linear_probing:
                sections.append('<div class="chain">')
            for entry_index, (url, code) in enumerate(entries):
                if entry_index and not linear_probing:
                    sections.append(
                        '<span class="arrow" aria-hidden="true">&rarr;</span>'
                    )
                short_url = self._short_url(code)
                trace_title = (
                    "Horner hash and linear probe calculation"
                    if linear_probing
                    else "Horner hash calculation"
                )
                trace = self._hash_trace(
                    url,
                    capacity,
                    linear_probing=linear_probing,
                    target_slot=bucket_index,
                )
                sections.append(
                    '<article class="node">'
                    '<span class="node-label">URL key</span>'
                    f"<code>{html.escape(url)}</code>"
                    '<span class="node-label">Short code</span>'
                    f"<code>{html.escape(code)}</code>"
                    '<span class="node-label">Short link</span>'
                    f'<a href="{html.escape(short_url, quote=True)}">'
                    f"{html.escape(short_url)}</a>"
                    f"<details><summary>{trace_title}</summary>"
                    f'<pre class="hash-trace">{html.escape(trace)}'
                    "</pre></details></article>"
                )
            if not linear_probing:
                sections.append("</div>")
            sections.append("</section>")

        return "".join(sections)

    @staticmethod
    def _hash_trace(
        key: str,
        capacity: int,
        linear_probing: bool = False,
        target_slot: int | None = None,
    ) -> str:
        value = 0
        steps = ["h0 = 0"]
        for position, character in enumerate(key, start=1):
            previous = value
            value = (value * 31 + ord(character)) % capacity
            steps.append(
                f"h{position} = ({previous} * 31 + ord({character!r})) "
                f"% {capacity} = {value}"
            )
        if linear_probing:
            home = value
            steps.append(f"home slot = {home}")
            if target_slot is not None:
                path: list[str] = []
                for probe in range(capacity):
                    slot = (home + probe) % capacity
                    is_target = slot == target_slot
                    steps.append(
                        f"probe {probe + 1}: ({home} + {probe}) "
                        f"% {capacity} = {slot}"
                    )
                    path.append(
                        f"{slot}({'저장' if is_target else '사용 중'})"
                    )
                    if is_target:
                        break
                else:
                    raise RuntimeError("stored slot is outside the probe sequence")
                steps.append(f"경로: 해시 {home} → " + " → ".join(path))
        return "\n".join(steps)

    def _send_html(self, status: int, document: str) -> None:
        body = document.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        content = f'<h1 class="error">Request error</h1><p>{html.escape(message)}</p>'
        self._send_html(status, _layout(content))

    def _send_not_found(self) -> None:
        self._send_error(404, "The requested short link or page was not found.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the URL shortener web server.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--table-type",
        choices=("hash", "linear_probing"),
        default="hash",
        help="hash table backend",
    )
    parser.add_argument(
        "--linear-capacity",
        type=int,
        default=8,
        help="fixed capacity for the linear-probing table (default: 8)",
    )
    args = parser.parse_args()
    if args.linear_capacity <= 0:
        parser.error("--linear-capacity must be a positive integer")
    configure_table(
        args.table_type,
        capacity=args.linear_capacity if args.table_type == "linear_probing" else None,
    )

    with HTTPServer(("0.0.0.0", args.port), ShortenerHandler) as server:
        print(f"Serving URL shortener on port {server.server_address[1]}")
        server.serve_forever()


if __name__ == "__main__":
    main()
