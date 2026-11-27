"""Tests for the Flask API endpoints and their error handling."""

import pytest

from app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


def test_health_returns_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("operation", "expected"),
    [("add", 7), ("subtract", 3), ("multiply", 10), ("divide", 2.5)],
)
def test_calculate_supported_operations(client, operation, expected):
    response = client.post("/calculate", json={"a": 5, "b": 2, "operation": operation})
    assert response.status_code == 200
    assert response.get_json() == {"result": expected}


def test_calculate_missing_field(client):
    response = client.post("/calculate", json={"a": 2, "b": 3})
    assert response.status_code == 400
    assert "operation" in response.get_json()["fields"]


def test_calculate_rejects_string_number(client):
    response = client.post("/calculate", json={"a": "2", "b": 3, "operation": "add"})
    assert response.status_code == 400
    assert response.get_json()["error"] == "'a' must be a number."


def test_calculate_rejects_boolean_as_number(client):
    response = client.post("/calculate", json={"a": True, "b": 3, "operation": "add"})
    assert response.status_code == 400


def test_calculate_rejects_unknown_operation(client):
    response = client.post("/calculate", json={"a": 2, "b": 3, "operation": "power"})
    assert response.status_code == 400


def test_calculate_rejects_division_by_zero(client):
    response = client.post("/calculate", json={"a": 4, "b": 0, "operation": "divide"})
    assert response.status_code == 400
    assert response.get_json()["error"] == "Cannot divide by zero."


def test_calculate_requires_json(client):
    response = client.post("/calculate", data="a=2&b=3")
    assert response.status_code == 415


def test_calculate_requires_json_object(client):
    response = client.post("/calculate", json=[2, 3])
    assert response.status_code == 400
