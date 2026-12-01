"""Unit tests for Lab 3 feature flags, health and metrics."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
from app import app  # noqa: E402


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def test_health(client):
    assert client.get("/health").get_json()["status"] == "UP"


def test_new_ui_off_by_default(client, monkeypatch):
    monkeypatch.delenv("FEATURE_NEW_UI", raising=False)
    assert client.get("/").get_json()["ui"] == "v1"


def test_new_ui_on(client, monkeypatch):
    monkeypatch.setenv("FEATURE_NEW_UI", "true")
    data = client.get("/").get_json()
    assert data["ui"] == "v2"
    assert "banner" in data


@pytest.mark.parametrize("value,expected", [("true", True), ("1", True), ("on", True),
                                            ("false", False), ("0", False), ("", False)])
def test_flag_parsing(client, monkeypatch, value, expected):
    monkeypatch.setenv("FEATURE_DISCOUNT", value)
    assert client.get("/flags").get_json()["discount"] is expected


def test_discount_applied(client, monkeypatch):
    monkeypatch.setenv("FEATURE_DISCOUNT", "true")
    data = client.get("/order/100").get_json()
    assert data["discount_applied"] is True
    assert data["final_price"] == 90.0


def test_discount_not_applied(client, monkeypatch):
    monkeypatch.setenv("FEATURE_DISCOUNT", "false")
    assert client.get("/order/100").get_json()["final_price"] == 100.0


def test_metrics_exposed(client):
    client.get("/health")
    body = client.get("/metrics").get_data(as_text=True)
    assert "app_requests_total" in body
    assert "app_request_latency_seconds" in body


def test_error_endpoint_returns_500(client):
    assert client.get("/error").status_code == 500
