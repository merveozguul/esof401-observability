import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from main import app  # noqa: E402


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def test_health_returns_ok(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_calculate_add(client):
    resp = client.get("/calculate?op=add&a=2&b=3")
    assert resp.status_code == 200
    assert resp.get_json()["result"] == 5


def test_calculate_divide_by_zero_is_client_error(client):
    resp = client.get("/calculate?op=divide&a=1&b=0")
    assert resp.status_code == 400


def test_calculate_overflow_is_server_error(client):
    resp = client.get("/calculate?op=power&a=10&b=1000")
    assert resp.status_code == 500


def test_calculate_unknown_op(client):
    assert client.get("/calculate?op=foo&a=1&b=1").status_code == 400


def test_convert_km_to_miles(client):
    resp = client.get("/convert?value=10&from=km&to=mi")
    assert resp.status_code == 200
    assert resp.get_json()["result"] == pytest.approx(6.213712, rel=1e-5)


def test_convert_temperature(client):
    resp = client.get("/convert?value=100&from=c&to=f")
    assert resp.get_json()["result"] == 212


def test_convert_incompatible_units(client):
    assert client.get("/convert?value=1&from=km&to=kg").status_code == 400


def test_metrics_exposes_request_counter(client):
    client.get("/health")
    body = client.get("/metrics").get_data(as_text=True)
    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
