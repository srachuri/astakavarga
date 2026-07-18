import threading
import urllib.error
import urllib.request
from contextlib import contextmanager
from http.server import HTTPServer
from urllib.parse import urlencode

from astakavarga.server import AstakavargaRequestHandler, parse_planet_houses


@contextmanager
def running_server():
    server = HTTPServer(("127.0.0.1", 0), AstakavargaRequestHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()


def test_parse_planet_houses_reads_checked_boxes_including_ascendant():
    fields = {
        "house_3__Su": ["on"],
        "house_10__Mo": ["on"],
        "house_7__As": ["on"],
    }
    planet_houses, missing = parse_planet_houses(fields)
    assert planet_houses["Su"] == 3
    assert planet_houses["Mo"] == 10
    assert planet_houses["As"] == 7
    assert set(missing) == {"Ma", "Me", "Ju", "Ve", "Sa"}


def test_get_root_serves_the_input_form():
    with running_server() as base_url:
        with urllib.request.urlopen(f"{base_url}/") as response:
            assert response.status == 200
            body = response.read().decode("utf-8")
            assert "Astakavarga Chart Input" in body
            assert 'action="/compute"' in body


def test_get_unknown_path_returns_404():
    with running_server() as base_url:
        try:
            urllib.request.urlopen(f"{base_url}/nope")
            assert False, "expected HTTPError"
        except urllib.error.HTTPError as exc:
            assert exc.code == 404


def test_post_compute_with_full_chart_returns_report_with_correct_checksums():
    form_data = {
        "house_10__Su": "on",
        "house_2__Mo": "on",
        "house_5__Ma": "on",
        "house_11__Me": "on",
        "house_4__Ju": "on",
        "house_12__Ve": "on",
        "house_7__Sa": "on",
        "house_1__As": "on",
    }
    with running_server() as base_url:
        data = urlencode(form_data).encode("utf-8")
        request = urllib.request.Request(f"{base_url}/compute", data=data, method="POST")
        with urllib.request.urlopen(request) as response:
            assert response.status == 200
            body = response.read().decode("utf-8")
            assert "Su Ashtakavarga" in body
            assert "Total bindus: 48" in body  # Su
            assert "Total bindus: 39" in body  # Ma and Sa both 39
            assert 'href="/"' in body


def test_post_compute_with_missing_planet_returns_400_with_error():
    form_data = {"house_10__Su": "on"}
    with running_server() as base_url:
        data = urlencode(form_data).encode("utf-8")
        request = urllib.request.Request(f"{base_url}/compute", data=data, method="POST")
        try:
            urllib.request.urlopen(request)
            assert False, "expected HTTPError"
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
            body = exc.read().decode("utf-8")
            assert "Missing placement" in body
            assert "As" in body
