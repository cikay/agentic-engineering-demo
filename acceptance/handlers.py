"""Step handlers: connect each spec step to the real app in Docker Compose.

The tests use their own Compose project and port, so they never touch the
developer's own containers or data.

What the app must provide:
- docker-compose.yml with the services api, postgres, redis, worker, beat
- no fixed container, volume or network names, and no fixed host ports
- .env.example with every setting, including API_PORT, POSTGRES_USER, POSTGRES_DB
- GET /health with {"status": "healthy" | "unhealthy",
  "parts": {"postgresql" | "redis" | "worker": "up" | "down"}}
- a Celery app at app.tasks.celery_app with a task named "test_job",
  and worker logs at INFO level
- Alembic, run with "alembic upgrade head" in the api container
"""

import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable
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

SERVICES = {"api", "postgres", "redis", "worker", "beat"}
# Name in the spec -> (Compose service, key in the health check)
PARTS = {
    "PostgreSQL": ("postgres", "postgresql"),
    "Redis": ("redis", "redis"),
    "the background worker": ("worker", "worker"),
}


class World:
    """The state of one scenario."""

    def __init__(self) -> None:
        self.health: dict = {}
        self.job_id = ""
        self.schema_before = ""
        self.command: subprocess.CompletedProcess | None = None

    def compose(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        assert COMPOSE_FILE.exists(), "docker-compose.yml does not exist yet"
        assert ENV_FILE.exists(), ".env.example does not exist yet"
        result = subprocess.run(
            [
                "docker",
                "compose",
                "-p",
                PROJECT,
                "-f",
                str(COMPOSE_FILE),
                "--env-file",
                str(ENV_FILE),
                *args,
            ],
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

    def reset(self) -> None:
        if COMPOSE_FILE.exists() and ENV_FILE.exists():
            self.check_isolation()
            self.compose("down", "--volumes", "--remove-orphans")

    def start(self) -> None:
        self.compose("up", "--detach", "--build", "--wait")

    def read_health(self) -> dict:
        url = f"http://localhost:{PORT}/health"
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:  # an unhealthy app may use an error status
            return json.load(error)

    def alembic(self, *args: str) -> subprocess.CompletedProcess:
        return self.compose("exec", "-T", "api", "alembic", *args, check=False)

    def schema_is_current(self) -> bool:
        result = self.alembic("current")
        assert result.returncode == 0, result.stderr
        return "(head)" in result.stdout

    def in_postgres(self, script: str) -> str:
        return self.compose("exec", "-T", "postgres", "sh", "-c", script).stdout

    def sql(self, query: str) -> str:
        return self.in_postgres(
            f'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "{query}"'
        ).strip()

    def schema(self) -> str:
        dump = self.in_postgres('pg_dump --schema-only -U "$POSTGRES_USER" "$POSTGRES_DB"')
        # New pg_dump versions print random \restrict tokens.
        lines = [x for x in dump.splitlines() if not x.startswith(("\\restrict", "\\unrestrict"))]
        return "\n".join(lines) + self.sql("SELECT version_num FROM alembic_version")

    def finished_jobs(self, job_id: str = r"[^\]]+") -> int:
        logs = self.compose("logs", "--no-color", "worker").stdout
        return len(re.findall(rf"Task test_job\[{job_id}\] succeeded", logs))


def wait_until(check: Callable[[], bool], seconds: float, message: str) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(0.5)
    raise AssertionError(f"{message} (waited {seconds} seconds)")


STEPS: list[tuple[re.Pattern, Callable]] = []


def step(pattern: str) -> Callable:
    def register(func: Callable) -> Callable:
        STEPS.append((re.compile(pattern), func))
        return func

    return register


def find_step(text: str) -> tuple[Callable, tuple[str, ...]]:
    matches = [(f, m.groups()) for p, f in STEPS if (m := p.fullmatch(text))]
    assert len(matches) == 1, f"{len(matches)} handlers match the step: {text}"
    return matches[0]


def run_step(world: World, source: str, text: str) -> None:
    try:
        func, args = find_step(text)
        func(world, *args)
    except Exception as error:
        raise AssertionError(f"{source}\n  step: {text}\n  {error}") from error


PART = "(" + "|".join(PARTS) + ")"


@step("the app is not running")
def app_not_running(world: World) -> None:
    if COMPOSE_FILE.exists() and ENV_FILE.exists():
        assert not world.compose("ps", "--services").stdout.split()


@step("the developer uses the example settings")
def example_settings(world: World) -> None:
    assert ENV_FILE.exists(), ".env.example does not exist yet"


@step("the developer starts the app with the start command")
def start_app(world: World) -> None:
    world.start()


@step("the API, PostgreSQL, Redis, the background worker and the scheduler are running")
def all_running(world: World) -> None:
    running = set(world.compose("ps", "--services", "--status", "running").stdout.split())
    assert SERVICES <= running, f"not running: {sorted(SERVICES - running)}"


@step("the app is running")
def app_running(world: World) -> None:
    world.start()

    def healthy() -> bool:
        try:
            return world.read_health()["status"] == "healthy"
        except OSError:
            return False

    wait_until(healthy, 60, "the app did not become healthy")


@step("the developer opens the health check")
def open_health(world: World) -> None:
    world.health = world.read_health()


@step("the health check says the app is (healthy|unhealthy)")
def health_status(world: World, status: str) -> None:
    assert world.health["status"] == status, world.health


@step(f"the health check shows {PART} as (working|down)")
def health_part(world: World, part: str, state: str) -> None:
    expected = "up" if state == "working" else "down"
    assert world.health["parts"][PARTS[part][1]] == expected, world.health


@step(f"{PART} stops")
def stop_part(world: World, part: str) -> None:
    world.compose("stop", PARTS[part][0])


@step("the developer sends a test job")
def send_job(world: World) -> None:
    result = world.compose(
        "exec", "-T", "worker", "celery", "-A", "app.tasks.celery_app", "call", "test_job"
    )
    world.job_id = result.stdout.split()[-1]


@step(r"the test job is shown as finished within (\d+) seconds")
def job_finished(world: World, seconds: str) -> None:
    wait_until(
        lambda: world.finished_jobs(re.escape(world.job_id)) == 1,
        int(seconds),
        "the test job did not finish",
    )


@step(r"the developer waits (\d+) minutes without sending a job")
def wait_minutes(world: World, minutes: str) -> None:
    time.sleep(int(minutes) * 60)


@step(r"at least (\d+) test job started by the scheduler is shown as finished")
def scheduled_jobs(world: World, count: str) -> None:
    # No job was sent by hand in this scenario, so every job is from the scheduler.
    assert world.finished_jobs() >= int(count), "the scheduler started no finished job"


@step("the database structure is not up to date")
def schema_old(world: World) -> None:
    # Every scenario starts with an empty database. Do not start the app here:
    # in one scenario, starting it is the action under test.
    if world.compose("ps", "--services", "--status", "running").stdout.split():
        assert not world.schema_is_current()


@step("the database structure is still not up to date")
def schema_still_old(world: World) -> None:
    assert not world.schema_is_current(), "starting the app changed the database structure"


@step("the developer runs the database update command")
def update_schema(world: World) -> None:
    world.command = world.alembic("upgrade", "head")


@step("the database structure is up to date")
def schema_current(world: World) -> None:
    if world.command is None:  # used as a precondition
        result = world.alembic("upgrade", "head")
        assert result.returncode == 0, result.stderr
        world.schema_before = world.schema()
    else:
        assert world.command.returncode == 0, world.command.stderr
    assert world.schema_is_current()


@step("the command finishes without an error")
def command_ok(world: World) -> None:
    assert world.command is not None and world.command.returncode == 0, world.command


@step("the database structure is unchanged")
def schema_unchanged(world: World) -> None:
    assert world.schema() == world.schema_before


@step("the developer saved some data in PostgreSQL")
def save_data(world: World) -> None:
    world.sql("CREATE TABLE acceptance_probe AS SELECT 42 AS value")


@step("the developer stops the app and starts it again")
def restart(world: World) -> None:
    world.compose("down")
    world.start()


@step("the saved data is still there")
def data_still_there(world: World) -> None:
    assert world.sql("SELECT value FROM acceptance_probe") == "42"
