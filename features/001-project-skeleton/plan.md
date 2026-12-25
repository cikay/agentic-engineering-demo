---
slug: project-skeleton
checkpoint: 4
plan_status: approved
created: 2026-12-25
---

# Architecture plan: project skeleton

**Goal:** one command starts the whole app, and all 11 acceptance tests pass.

## Main choices
- Python 3.13 and PostgreSQL 17 in Docker. Exact library versions are pinned in `pyproject.toml`.
- Normal (not async) SQLAlchemy with `psycopg`. The API and Celery can then share the same code.
- One Docker image for the API, the worker and the scheduler. Only the start command is different.

## Files
- `app/main.py` creates the FastAPI app. `app/config.py` reads the settings.
- `app/api/health.py` has `GET /health`. `app/services/health.py` combines the results.
- `app/repositories/` has three small checks: PostgreSQL, Redis and the worker.
- `app/domain/health.py` has the rule: the app is healthy only if every part is up.
- `app/tasks/celery_app.py` has the Celery setup, the schedule and `test_job`.
- `migrations/` has the Alembic setup and one empty first migration.
- Also: `Dockerfile`, `docker-compose.yml`, `.env.example`, `README.md`, and unit tests in `tests/`.

## Docker Compose
- Services: `api`, `postgres`, `redis`, `worker`, `beat`. Only the API port is open to your computer.
- PostgreSQL data is in a named volume, so it stays after a restart.
- Docker's own check of `api` only asks "does it answer?". The API can then stay up when another part is down.

## Behavior
- `/health` returns 200 when healthy and 503 when not, with `up` or `down` for each part.
- Each check gives up after about 2 seconds when a part is stopped. A part that is frozen but not stopped can take longer. If Redis is down, the worker is shown as down too.
- Known limit, accepted by the user on 2026-12-25: if Redis stops during a health check, that request can hang for minutes. The cause is the Celery ping in `app/repositories/worker.py`. A possible fix is a worker heartbeat in Redis.
- The scheduler sends `test_job` every minute, in UTC. The worker log shows when it finished.
- Migrations never run at start. The command is `docker compose exec api alembic upgrade head`.

## Order of work
1. Settings, Docker files, and an API that starts.
2. Health rule and checks, with unit tests written first.
3. Celery worker, scheduler and test job.
4. Alembic and the first migration.
5. Run all checks: acceptance tests, unit tests (80% coverage), `ruff`, and the layer check.
6. Break some parts on purpose, to prove that the test handlers catch real problems.

## Not in this plan
- Users, donations, quota, messages, login, CI and deployment.
- After this feature: finish onboarding with the app check.

## Test strategy
- Acceptance tests run against the real app in Docker Compose.
- Unit tests run inside Docker, because the app uses Python 3.13 (approved by the user).
- Validation: start the app, call the health check, and run the Celery test job.

## Charter check
- All charter rules are followed. No amendments are needed.
