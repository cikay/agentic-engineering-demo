"""General tools for the acceptance tests: run the app, send requests, run SQL.

Nothing in this file knows about a feature. Feature code is in acceptance/steps/.

The tests use their own Compose project and port, so they never touch the
developer's own containers or data.

There are two ways to get a running app:
- fresh_app(): remove everything first. For tests about starting and stopping.
- shared_app(): start the app once, and only clear the tables between tests.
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
import urllib.error
import urllib.request
from pathlib import Path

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

    def compose(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        assert COMPOSE_FILE.exists(), "docker-compose.yml does not exist"
        assert ENV_FILE.exists(), ".env.example does not exist"
        command = ["docker", "compose", "-p", PROJECT, "-f", str(COMPOSE_FILE)]
        result = subprocess.run(
            [*command, "--env-file", str(ENV_FILE), *args],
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
        if not World.shared_app_is_running:
            self.remove_app()
            self.start()
            result = self.alembic("upgrade", "head")
            assert result.returncode == 0, result.stderr
            World.shared_app_is_running = True
        tables = self.sql(
            "SELECT string_agg(quote_ident(tablename), ',') FROM pg_tables "
            "WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
        )
        if tables:
            self.sql(f"TRUNCATE {tables}")

    def finish(self) -> None:
        """Clean up after a test. The shared app keeps running for the next test."""
        if not World.shared_app_is_running:
            self.remove_app()

    # Requests and the database

    def request(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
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
