"""Steps for features/001-project-skeleton.

What the app must provide:
- GET /health with {"status": "healthy" | "unhealthy",
  "parts": {"postgresql" | "redis" | "worker": "up" | "down"}}
- a Celery app at app.tasks.celery_app with a task named "test_job",
  and worker logs at INFO level
"""

import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass, field

from acceptance.handlers import step
from acceptance.world import ENV_FILE, World

SERVICES = {"api", "postgres", "redis", "worker", "beat"}
# Name in the spec -> (Compose service, key in the health check)
PARTS = {
    "PostgreSQL": ("postgres", "postgresql"),
    "Redis": ("redis", "redis"),
    "the background worker": ("worker", "worker"),
}
PART = "(" + "|".join(PARTS) + ")"


@dataclass
class Skeleton:
    health: dict = field(default_factory=dict)
    job_id: str = ""
    schema_before: str = ""
    command: subprocess.CompletedProcess | None = None


def read_health(world: World) -> dict:
    return world.request("GET", "/health")[1]


def schema_is_current(world: World) -> bool:
    result = world.alembic("current")
    assert result.returncode == 0, result.stderr
    return "(head)" in result.stdout


def read_schema(world: World) -> str:
    dump = world.in_postgres('pg_dump --schema-only -U "$POSTGRES_USER" "$POSTGRES_DB"')
    # New pg_dump versions print random \restrict tokens.
    lines = [x for x in dump.splitlines() if not x.startswith(("\\restrict", "\\unrestrict"))]
    return "\n".join(lines) + world.sql("SELECT version_num FROM alembic_version")


def finished_jobs(world: World, job_id: str = r"[^\]]+") -> int:
    logs = world.compose("logs", "--no-color", "worker").stdout
    return len(re.findall(rf"Task test_job\[{job_id}\] succeeded", logs))


def wait_until(check: Callable[[], bool], seconds: float, message: str) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(0.5)
    raise AssertionError(f"{message} (waited {seconds} seconds)")


@step("the app is not running")
def app_not_running(world: World) -> None:
    world.fresh_app()
    assert not world.compose("ps", "--services").stdout.split()


@step("the developer uses the example settings")
def example_settings(world: World) -> None:
    assert ENV_FILE.exists(), ".env.example does not exist"


@step("the developer starts the app with the start command")
def start_app(world: World) -> None:
    world.start()


@step("the API, PostgreSQL, Redis, the background worker and the scheduler are running")
def all_running(world: World) -> None:
    missing = SERVICES - world.running_services()
    assert not missing, f"not running: {sorted(missing)}"


@step("the app is running")
def app_running(world: World) -> None:
    world.fresh_app()
    world.start()

    def healthy() -> bool:
        try:
            return read_health(world)["status"] == "healthy"
        except OSError:
            return False

    wait_until(healthy, 60, "the app did not become healthy")


@step("the developer opens the health check")
def open_health(world: World) -> None:
    world.data(Skeleton).health = read_health(world)


@step("the health check says the app is (healthy|unhealthy)")
def health_status(world: World, status: str) -> None:
    health = world.data(Skeleton).health
    assert health["status"] == status, health


@step(f"the health check shows {PART} as (working|down)")
def health_part(world: World, part: str, state: str) -> None:
    health = world.data(Skeleton).health
    expected = "up" if state == "working" else "down"
    assert health["parts"][PARTS[part][1]] == expected, health


@step(f"{PART} stops")
def stop_part(world: World, part: str) -> None:
    world.compose("stop", PARTS[part][0])


@step("the developer sends a test job")
def send_job(world: World) -> None:
    result = world.compose(
        "exec", "-T", "worker", "celery", "-A", "app.tasks.celery_app", "call", "test_job"
    )
    world.data(Skeleton).job_id = result.stdout.split()[-1]


@step(r"the test job is shown as finished within (\d+) seconds")
def job_finished(world: World, seconds: str) -> None:
    job_id = re.escape(world.data(Skeleton).job_id)
    wait_until(
        lambda: finished_jobs(world, job_id) == 1, int(seconds), "the test job did not finish"
    )


@step(r"the developer waits (\d+) minutes without sending a job")
def wait_minutes(world: World, minutes: str) -> None:
    time.sleep(int(minutes) * 60)


@step(r"at least (\d+) test job started by the scheduler is shown as finished")
def scheduled_jobs(world: World, count: str) -> None:
    # No job was sent by hand in this scenario, so every job is from the scheduler.
    assert finished_jobs(world) >= int(count), "the scheduler started no finished job"


@step("the database structure is not up to date")
def schema_old(world: World) -> None:
    # A fresh database is not up to date. Do not start the app here: in one scenario,
    # starting it is the action under test. In another one, a fresh app runs already.
    if World.shared_app_is_running:
        world.fresh_app()
    if world.running_services():
        assert not schema_is_current(world)


@step("the database structure is still not up to date")
def schema_still_old(world: World) -> None:
    assert not schema_is_current(world), "starting the app changed the database structure"


@step("the developer runs the database update command")
def update_schema(world: World) -> None:
    world.data(Skeleton).command = world.alembic("upgrade", "head")


@step("the database structure is up to date")
def schema_current(world: World) -> None:
    data = world.data(Skeleton)
    if data.command is None:  # used as a precondition
        result = world.alembic("upgrade", "head")
        assert result.returncode == 0, result.stderr
        data.schema_before = read_schema(world)
    else:
        assert data.command.returncode == 0, data.command.stderr
    assert schema_is_current(world)


@step("the command finishes without an error")
def command_ok(world: World) -> None:
    command = world.data(Skeleton).command
    assert command is not None and command.returncode == 0, command


@step("the database structure is unchanged")
def schema_unchanged(world: World) -> None:
    assert read_schema(world) == world.data(Skeleton).schema_before


@step("the developer saved some data in PostgreSQL")
def save_data(world: World) -> None:
    world.sql("CREATE TABLE acceptance_probe AS SELECT 42 AS value")


@step("the developer stops the app and starts it again")
def restart(world: World) -> None:
    world.restart()


@step("the saved data is still there")
def data_still_there(world: World) -> None:
    assert world.sql("SELECT value FROM acceptance_probe") == "42"
