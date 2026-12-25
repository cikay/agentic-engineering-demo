"""These tests use the real PostgreSQL and Redis from Docker Compose."""

import redis
from kombu.exceptions import OperationalError
from sqlalchemy import create_engine

from app.repositories import cache, database, worker


def test_database_is_up():
    assert database.is_up() is True


def test_database_is_down(monkeypatch):
    closed_port = create_engine("postgresql+psycopg://user:pass@127.0.0.1:1/db")
    monkeypatch.setattr(database, "engine", closed_port)
    assert database.is_up() is False


def test_redis_is_up():
    assert cache.is_up() is True


def test_redis_is_down(monkeypatch):
    monkeypatch.setattr(cache, "client", redis.Redis(host="127.0.0.1", port=1))
    assert cache.is_up() is False


def test_worker_is_up_when_it_answers(monkeypatch):
    monkeypatch.setattr(worker.client.control, "ping", lambda **_: [{"w1": {"ok": "pong"}}])
    assert worker.is_up() is True


def test_worker_is_down_when_nobody_answers(monkeypatch):
    monkeypatch.setattr(worker.client.control, "ping", lambda **_: [])
    assert worker.is_up() is False


def test_worker_is_down_when_the_broker_fails(monkeypatch):
    def fail(**_):
        raise OperationalError("no broker")

    monkeypatch.setattr(worker.client.control, "ping", fail)
    assert worker.is_up() is False
