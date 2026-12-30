"""General tools for the acceptance tests: run the app, send requests, run SQL.

Nothing in this file knows about a feature. Feature code is in acceptance/steps/.

The tests use their own Compose project and port, so they never touch the
developer's own containers or data.

There are two ways to get a running app:
- fresh_app(): remove everything first. For tests about starting and stopping.
- shared_app(): start the app once, and create the tables again for each test.
  This is much faster. Use it for normal features.

What the app must provide:
- docker-compose.yml with the services api, postgres, redis, worker, beat
- no fixed container, volume or network names, and no fixed host ports
- .env.example with every setting, including API_PORT, POSTGRES_USER, POSTGRES_DB
- Alembic, run with "alembic upgrade head" in the api container
"""

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
COMPOSE_FILE = ROOT / "docker-compose.yml"
ENV_FILE = ROOT / ".env.example"
PROJECT = os.environ.get("ACCEPTANCE_PROJECT", "suspended_messages_acceptance")
PORT = os.environ.get("ACCEPTANCE_API_PORT", "18000")

# In a parallel run, pytest-xdist names its groups gw0, gw1, ...
# Each group gets its own Compose project and port.
if GROUP := os.environ.get("PYTEST_XDIST_WORKER"):
    PROJECT = f"{PROJECT}_{GROUP}"
    PORT = str(int(PORT) + int(GROUP.removeprefix("gw")))


def wait_until(check: Callable[[], bool], seconds: float, message: str) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(0.5)
    raise AssertionError(f"{message} (waited {seconds} seconds)")


class World:
    """One test: its connection to the app, and the data its steps share."""

    # True while the shared app runs and no test has stopped a part of it.
    shared_app_is_running = False

    def __init__(self) -> None:
        self._data: dict[type, object] = {}

    def data[T](self, kind: type[T]) -> T:
        """The data that the steps of one feature share. Each test starts with a new one."""
        return self._data.setdefault(kind, kind())  # type: ignore[return-value]

    # The app

    def compose_command(self, *args: str) -> list[str]:
        assert COMPOSE_FILE.exists(), "docker-compose.yml does not exist"
        assert ENV_FILE.exists(), ".env.example does not exist"
        command = ["docker", "compose", "-p", PROJECT, "-f", str(COMPOSE_FILE)]
        return [*command, "--env-file", str(ENV_FILE), *args]

    def compose(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        result = subprocess.run(
            self.compose_command(*args),
            cwd=ROOT,
            env={**os.environ, "API_PORT": PORT},
            capture_output=True,
            text=True,
            timeout=600,
        )
        if check:
            assert result.returncode == 0, (
                f"docker compose {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}"
            )
        return result

    def running_services(self) -> set[str]:
        return set(self.compose("ps", "--services", "--status", "running").stdout.split())

    def start(self) -> None:
        self.compose("up", "--detach", "--build", "--wait")

    def stop(self, service: str) -> None:
        World.shared_app_is_running = False  # the next test starts a new one
        self.compose("stop", service)

    def restart(self) -> None:
        World.shared_app_is_running = False  # the next test starts a new one
        self.compose("down")
        self.start()

    def check_isolation(self) -> None:
        """Stop if a cleanup could delete data outside the test project."""
        config = json.loads(self.compose("config", "--format", "json").stdout)
        for name, service in config["services"].items():
            assert "container_name" not in service, f"{name} has a fixed container_name"
            for mount in service.get("volumes") or []:
                assert not (
                    name == "postgres"
                    and mount["type"] == "bind"
                    and "/var/lib/postgresql" in mount["target"]
                ), "PostgreSQL data must be in a named volume, not a host folder"
        for name, volume in (config.get("volumes") or {}).items():
            assert not volume.get("external"), f"volume {name} is external"
            assert volume["name"].startswith(PROJECT), f"volume {name} has a fixed name"

    def remove_app(self) -> None:
        World.shared_app_is_running = False
        self.check_isolation()
        self.compose("down", "--volumes", "--remove-orphans")

    def fresh_app(self) -> None:
        """Remove everything, so that the test starts from zero."""
        self.remove_app()

    def shared_app(self) -> None:
        """Make sure that the app runs with the newest tables and no data in PostgreSQL.

        Redis is not cleared, because no feature saves data there yet.
        """
        if World.shared_app_is_running:
            result = self.alembic("downgrade", "base")
            assert result.returncode == 0, result.stderr
        else:
            self.remove_app()
            self.start()
        result = self.alembic("upgrade", "head")
        assert result.returncode == 0, result.stderr
        World.shared_app_is_running = True

    def finish(self) -> None:
        """Clean up after a test. The shared app keeps running for the next test."""
        if not World.shared_app_is_running:
            self.remove_app()

    # Requests and the database

    def request(self, method: str, path: str, body: dict | None = None) -> tuple[int, Any]:
        """Send a request to the API. Returns the HTTP status and the JSON answer."""
        request = urllib.request.Request(
            f"http://localhost:{PORT}{path}",
            method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            answer = error.read().decode()
            try:
                return error.code, json.loads(answer)
            except json.JSONDecodeError:
                raise AssertionError(
                    f"{method} {path} answered {error.code} without JSON: {answer}"
                ) from error

    def alembic(self, *args: str) -> subprocess.CompletedProcess:
        return self.compose("exec", "-T", "api", "alembic", *args, check=False)

    def in_postgres(self, script: str) -> str:
        return self.compose("exec", "-T", "postgres", "sh", "-c", script).stdout

    def sql(self, query: str) -> str:
        return self.in_postgres(
            f'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "{query}"'
        ).strip()

    @contextmanager
    def hold_saves(self, table: str) -> Generator[None]:
        """PostgreSQL holds every new save in the table until the block ends.

        Reading still works. Use it with wait_for_saves() to make many requests
        continue at the same moment, so that a test has a real race every time.
        """
        psql = 'exec psql -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
        lock = subprocess.Popen(
            self.compose_command("exec", "-T", "postgres", "sh", "-c", psql),
            cwd=ROOT,
            env={**os.environ, "API_PORT": PORT},
            stdin=subprocess.PIPE,
            text=True,
        )
        assert lock.stdin
        try:
            lock.stdin.write(f"BEGIN; LOCK TABLE {table} IN SHARE MODE;\n")
            lock.stdin.flush()
            held = f"relation = '{table}'::regclass AND mode = 'ShareLock' AND granted"
            wait_until(
                lambda: self.sql(f"SELECT count(*) FROM pg_locks WHERE {held}") == "1",
                10,
                f"could not hold the saves in {table}",
            )
            yield
        finally:
            lock.stdin.close()  # psql ends, and PostgreSQL lets every save continue
            lock.wait(timeout=10)

    def wait_for_saves(self, table: str, count: int) -> None:
        """Wait until this many saves are held at the same time."""
        held = f"relation = '{table}'::regclass AND NOT granted"
        wait_until(
            lambda: self.sql(f"SELECT count(*) FROM pg_locks WHERE {held}") == str(count),
            20,
            f"{count} saves in {table} did not wait at the same time",
        )

    def wait_for_blocked(self, count: int) -> None:
        """Wait until this many requests are blocked in PostgreSQL, for any reason.

        Use it instead of wait_for_saves() when the app lets requests wait for each other
        before they save.
        """
        waiting = "datname = current_database() AND wait_event_type = 'Lock'"
        blocked = f"SELECT count(*) FROM pg_stat_activity WHERE {waiting}"
        wait_until(
            lambda: self.sql(blocked) == str(count),
            20,
            f"{count} requests did not wait at the same time",
        )
