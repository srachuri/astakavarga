from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from bhavatbhavam.engine import compute_full_matrix
from bhavatbhavam.form import generate_form_html
from bhavatbhavam.models import Chart, NODES, PLANETS
from bhavatbhavam.report import render_report
from bhavatbhavam.theme import THEME_BASE, VIEWPORT_META


def _message_page(title: str, message_html: str) -> str:
    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n"
        f"<title>{title}</title>\n<style>{THEME_BASE}</style>\n</head>\n"
        f'<body>\n<div class="page">\n<h1>{title}</h1>\n{message_html}\n'
        "</div>\n</body>\n</html>\n"
    )


def parse_chart_fields(fields: dict[str, list[str]]) -> tuple[Chart | None, list[str]]:
    """
    fields: output of urllib.parse.parse_qs on a submitted form body.
    Returns (chart, missing). missing lists "Lagna" and/or any of the 7
    planets not placed; Ra/Ke are optional. chart is None when anything
    required is missing.
    """
    lagna_values = fields.get("lagna_rashi")
    lagna_rashi = None
    if lagna_values:
        try:
            candidate = int(lagna_values[0])
            if 1 <= candidate <= 12:
                lagna_rashi = candidate
        except ValueError:
            pass

    planets: dict[str, int] = {}
    nodes: dict[str, int] = {}
    for rashi in range(1, 13):
        for planet in PLANETS:
            if fields.get(f"rashi_{rashi}__{planet}"):
                planets[planet] = rashi
        for node in NODES:
            if fields.get(f"rashi_{rashi}__{node}"):
                nodes[node] = rashi

    missing = []
    if lagna_rashi is None:
        missing.append("Lagna")
    missing += [planet for planet in PLANETS if planet not in planets]

    if missing:
        return None, missing

    return Chart(lagna_rashi=lagna_rashi, planets=planets, nodes=nodes), []


class BhavatBhavamRequestHandler(BaseHTTPRequestHandler):
    def _send_html(self, html: str, status: int = 200) -> None:
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/":
            self._send_html(generate_form_html())
        else:
            self._send_html(
                _message_page("404 Not Found", '<p><a href="/" class="btn-ghost">Back to chart</a></p>'),
                status=404,
            )

    def do_POST(self) -> None:
        if self.path != "/compute":
            self._send_html(
                _message_page("404 Not Found", '<p><a href="/" class="btn-ghost">Back to chart</a></p>'),
                status=404,
            )
            return

        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length).decode("utf-8")
        fields = parse_qs(raw_body)

        chart, missing = parse_chart_fields(fields)

        if missing:
            self._send_html(
                _message_page(
                    "Missing placement",
                    f'<p class="error">Please place: {", ".join(missing)}</p>'
                    '<p><a href="/" class="btn-ghost">Back to chart</a></p>',
                ),
                status=400,
            )
            return

        matrix = compute_full_matrix(chart)
        html = render_report(chart, matrix)
        html = html.replace(
            "</div>\n<script>",
            '<p style="margin-top:2rem"><a href="/" class="btn-ghost">New chart</a></p>\n</div>\n<script>',
        )
        self._send_html(html)

    def log_message(self, format: str, *args) -> None:
        pass


def run(port: int = 8000) -> None:
    server = HTTPServer(("127.0.0.1", port), BhavatBhavamRequestHandler)
    print(f"Bhavat Bhavam form running at http://127.0.0.1:{port}/")
    server.serve_forever()
