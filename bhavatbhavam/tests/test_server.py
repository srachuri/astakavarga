import threading
import urllib.error
import urllib.request
from contextlib import contextmanager
from http.server import HTTPServer
from urllib.parse import urlencode

from bhavatbhavam.server import BhavatBhavamRequestHandler, parse_chart_fields


@contextmanager
def running_server():
    server = HTTPServer(("127.0.0.1", 0), BhavatBhavamRequestHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()


def test_parse_chart_fields_reports_missing_planets():
    fields = {
        "lagna_rashi": ["5"],
        "rashi_5__Su": ["on"],
        "rashi_10__Mo": ["on"],
    }
    chart, missing = parse_chart_fields(fields)
    assert chart is None
    assert set(missing) == {"Ma", "Me", "Ju", "Ve", "Sa"}


def test_parse_chart_fields_builds_chart_when_lagna_and_all_planets_present():
    fields = {
        "lagna_rashi": ["5"],
        "rashi_3__Su": ["on"],
        "rashi_10__Mo": ["on"],
        "rashi_7__Ma": ["on"],
        "rashi_4__Me": ["on"],
        "rashi_1__Ju": ["on"],
        "rashi_4__Ve": ["on"],
        "rashi_1__Sa": ["on"],
        "rashi_2__Ra": ["on"],
    }
    chart, missing = parse_chart_fields(fields)
    assert missing == []
    assert chart.lagna_rashi == 5
    assert chart.planets == {"Su": 3, "Mo": 10, "Ma": 7, "Me": 4, "Ju": 1, "Ve": 4, "Sa": 1}
    assert chart.nodes == {"Ra": 2}


def test_parse_chart_fields_reports_missing_lagna():
    fields = {"rashi_3__Su": ["on"]}
    chart, missing = parse_chart_fields(fields)
    assert chart is None
    assert "Lagna" in missing


def test_get_root_serves_the_input_form():
    with running_server() as base_url:
        with urllib.request.urlopen(f"{base_url}/") as response:
            assert response.status == 200
            body = response.read().decode("utf-8")
            assert "Bhavat Bhavam Chart Input" in body
            assert 'action="/compute"' in body


def test_get_unknown_path_returns_404():
    with running_server() as base_url:
        try:
            urllib.request.urlopen(f"{base_url}/nope")
            assert False, "expected HTTPError"
        except urllib.error.HTTPError as exc:
            assert exc.code == 404


def test_post_compute_with_full_chart_returns_report():
    form_data = {
        "lagna_rashi": "5",
        "rashi_3__Su": "on",
        "rashi_10__Mo": "on",
        "rashi_7__Ma": "on",
        "rashi_4__Me": "on",
        "rashi_1__Ju": "on",
        "rashi_4__Ve": "on",
        "rashi_1__Sa": "on",
    }
    with running_server() as base_url:
        data = urlencode(form_data).encode("utf-8")
        request = urllib.request.Request(f"{base_url}/compute", data=data, method="POST")
        with urllib.request.urlopen(request) as response:
            assert response.status == 200
            body = response.read().decode("utf-8")
            assert "House-from-House Matrix" in body
            assert 'href="/"' in body


def test_post_compute_with_missing_lagna_returns_400_with_error():
    form_data = {"rashi_3__Su": "on"}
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
            assert "Lagna" in body


def test_parse_chart_fields_rejects_non_integer_lagna_rashi():
    """Non-integer lagna_rashi should be treated as missing."""
    fields = {
        "lagna_rashi": ["abc"],
        "rashi_3__Su": ["on"],
        "rashi_10__Mo": ["on"],
        "rashi_7__Ma": ["on"],
        "rashi_4__Me": ["on"],
        "rashi_1__Ju": ["on"],
        "rashi_4__Ve": ["on"],
        "rashi_1__Sa": ["on"],
    }
    chart, missing = parse_chart_fields(fields)
    assert chart is None
    assert "Lagna" in missing


def test_parse_chart_fields_rejects_out_of_range_lagna_rashi():
    """lagna_rashi outside 1-12 should be treated as missing."""
    fields = {
        "lagna_rashi": ["99"],
        "rashi_3__Su": ["on"],
        "rashi_10__Mo": ["on"],
        "rashi_7__Ma": ["on"],
        "rashi_4__Me": ["on"],
        "rashi_1__Ju": ["on"],
        "rashi_4__Ve": ["on"],
        "rashi_1__Sa": ["on"],
    }
    chart, missing = parse_chart_fields(fields)
    assert chart is None
    assert "Lagna" in missing


def test_post_compute_with_non_integer_lagna_rashi_returns_400_with_error():
    """HTTP request with non-integer lagna_rashi should return 400, not drop connection."""
    form_data = {
        "lagna_rashi": "abc",
        "rashi_3__Su": "on",
        "rashi_10__Mo": "on",
        "rashi_7__Ma": "on",
        "rashi_4__Me": "on",
        "rashi_1__Ju": "on",
        "rashi_4__Ve": "on",
        "rashi_1__Sa": "on",
    }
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
            assert "Lagna" in body


def test_post_compute_with_out_of_range_lagna_rashi_returns_400_with_error():
    """HTTP request with out-of-range lagna_rashi should return 400."""
    form_data = {
        "lagna_rashi": "99",
        "rashi_3__Su": "on",
        "rashi_10__Mo": "on",
        "rashi_7__Ma": "on",
        "rashi_4__Me": "on",
        "rashi_1__Ju": "on",
        "rashi_4__Ve": "on",
        "rashi_1__Sa": "on",
    }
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
            assert "Lagna" in body
