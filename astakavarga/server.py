from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

from astakavarga.engine import compute_all_bhinnashtakavarga
from astakavarga.form import generate_form_html
from astakavarga.models import PLANETS, build_chart
from astakavarga.report import generate_html
from astakavarga.theme import THEME_BASE, VIEWPORT_META


def _message_page(title: str, message_html: str) -> str:
    return (
        "<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
        f"{VIEWPORT_META}\n"
        f"<title>{title}</title>\n<style>{THEME_BASE}</style>\n</head>\n"
        f'<body>\n<div class="page">\n<h1>{title}</h1>\n{message_html}\n'
        "</div>\n</body>\n</html>\n"
    )


def parse_planet_houses(fields: dict[str, list[str]]) -> tuple[dict[str, int], list[str]]:
    """
    fields: output of urllib.parse.parse_qs on a submitted form body.
    Returns (planet_houses, missing_planets). Houses are Kalapurusha-fixed
    (House N == rashi N), so there is no lagna_rashi to parse. "As" is
    placed like any other point.
    """
    planet_houses: dict[str, int] = {}
    for house in range(1, 13):
        for planet in PLANETS:
            if fields.get(f"house_{house}__{planet}"):
                planet_houses[planet] = house

    missing = [planet for planet in PLANETS if planet not in planet_houses]
    return planet_houses, missing


class AstakavargaRequestHandler(BaseHTTPRequestHandler):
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

        planet_houses, missing = parse_planet_houses(fields)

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

        chart = build_chart(planet_houses=planet_houses)
        result = compute_all_bhinnashtakavarga(chart)
        html = generate_html(result, chart)
        html = html.replace(
            "</div>\n</body>",
            '<p style="margin-top:2rem"><a href="/" class="btn-ghost">New chart</a></p>\n</div>\n</body>',
        )
        self._send_html(html)

    def log_message(self, format: str, *args) -> None:
        pass


def run(port: int = 8000) -> None:
    server = HTTPServer(("127.0.0.1", port), AstakavargaRequestHandler)
    print(f"Astakavarga form running at http://127.0.0.1:{port}/")
    server.serve_forever()
