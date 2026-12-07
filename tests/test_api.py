"""Acceptance tests A1-A8 from SPEC.md."""

import pytest
from fastapi.testclient import TestClient

from sensor_api.main import app, reset_store

client = TestClient(app)


@pytest.fixture(autouse=True)
def empty_store():
    reset_store()
    yield
    reset_store()


def post(sensor_id, value, unit):
    return client.post(
        "/readings", json={"sensor_id": sensor_id, "value": value, "unit": unit}
    )


def test_A1_post_returns_201_with_id_1_and_is_listed():
    resp = post("t1", 21.5, "C")
    assert resp.status_code == 201
    body = resp.json()
    assert body == {"id": 1, "sensor_id": "t1", "value": 21.5, "unit": "C"}
    assert client.get("/readings").json() == [body]


def test_A2_unit_F_returns_422():
    assert post("t1", 21.5, "F").status_code == 422


def test_A3_missing_value_returns_422():
    resp = client.post("/readings", json={"sensor_id": "t1", "unit": "C"})
    assert resp.status_code == 422


def test_A4_value_5000_returns_422():
    assert post("t1", 5000, "C").status_code == 422


def test_A5_filter_by_sensor_id():
    post("t1", 21.5, "C")
    post("h1", 40, "%")
    post("t1", 22.5, "C")
    resp = client.get("/readings", params={"sensor_id": "t1"})
    assert resp.status_code == 200
    assert [r["value"] for r in resp.json()] == [21.5, 22.5]


def test_A6_stats():
    for v in (20, 22, 27):
        post("t1", v, "C")
    resp = client.get("/stats/t1")
    assert resp.status_code == 200
    body = resp.json()
    assert body["count"] == 3
    assert body["min"] == 20
    assert body["max"] == 27
    assert body["mean"] == 23.0


def test_A7_unknown_sensor_stats_returns_404():
    assert client.get("/stats/nope").status_code == 404


def test_A8_dashboard_escapes_user_text():
    assert post("<b>x</b>", 1, "C").status_code == 201
    html = client.get("/").text
    assert "&lt;b&gt;x&lt;/b&gt;" in html
    assert "<b>x</b>" not in html
