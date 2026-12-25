"""These tests use the real PostgreSQL and Redis from Docker Compose."""

import threading
import time

import pytest
import redis
from celery import Celery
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


@pytest.mark.parametrize("error", [OperationalError("no broker"), redis.ConnectionError("lost")])
def test_worker_is_down_when_the_broker_fails(monkeypatch, error):
    def fail(**_):
        raise error

    monkeypatch.setattr(worker.client.control, "ping", fail)
    assert worker.is_up() is False


def test_worker_is_down_when_redis_is_unreachable(monkeypatch):
    monkeypatch.setattr(worker, "client", Celery(broker="redis://127.0.0.1:1/0"))
    assert worker.is_up() is False


def test_many_worker_checks_at_the_same_time_all_finish(monkeypatch):
    # Slow connections make the checks overlap. FastAPI runs up to 40 at the same time.
    connect = redis.Connection.connect

    def slow_connect(self):
        time.sleep(0.02)
        connect(self)

    monkeypatch.setattr(redis.Connection, "connect", slow_connect)
    # No worker runs here, so each check waits for its timeout and then says "down".
    results = []
    threads = [
        threading.Thread(target=lambda: results.append(worker.is_up()), daemon=True)
        for _ in range(40)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
        assert not thread.is_alive(), "a worker check is stuck"
    assert results == [False] * 40
