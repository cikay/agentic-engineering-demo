import pytest
from fastapi.testclient import TestClient

from app.domain.health import Health
from app.main import app
from app.repositories import cache, database, worker
from app.services.health import get_health


@pytest.mark.parametrize(
    ("parts", "healthy"),
    [
        ({"postgresql": True, "redis": True}, True),
        ({"postgresql": False, "redis": True}, False),
        ({"postgresql": False, "redis": False}, False),
    ],
)
def test_app_is_healthy_only_if_every_part_is_up(parts, healthy):
    assert Health(parts).healthy is healthy


def set_parts(monkeypatch, *, postgresql=True, redis=True, worker_up=True):
    monkeypatch.setattr(database, "is_up", lambda: postgresql)
    monkeypatch.setattr(cache, "is_up", lambda: redis)
    monkeypatch.setattr(worker, "is_up", lambda: worker_up)


@pytest.mark.parametrize(
    ("down", "expected"),
    [
        ({}, {"postgresql": True, "redis": True, "worker": True}),
        ({"postgresql": False}, {"postgresql": False, "redis": True, "worker": True}),
        ({"worker_up": False}, {"postgresql": True, "redis": True, "worker": False}),
        ({"redis": False}, {"postgresql": True, "redis": False, "worker": False}),
    ],
)
def test_service_reports_each_part(monkeypatch, down, expected):
    set_parts(monkeypatch, **down)
    assert get_health().parts == expected


def test_worker_is_not_asked_when_redis_is_down(monkeypatch):
    set_parts(monkeypatch, redis=False)

    def fail():
        raise AssertionError("the worker must not be asked")

    monkeypatch.setattr(worker, "is_up", fail)
    assert get_health().parts["worker"] is False


def test_health_endpoint_when_healthy(monkeypatch):
    set_parts(monkeypatch)
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "parts": {"postgresql": "up", "redis": "up", "worker": "up"},
    }


def test_health_endpoint_when_a_part_is_down(monkeypatch):
    set_parts(monkeypatch, postgresql=False)
    response = TestClient(app).get("/health")
    assert response.status_code == 503
    assert response.json() == {
        "status": "unhealthy",
        "parts": {"postgresql": "down", "redis": "up", "worker": "up"},
    }
