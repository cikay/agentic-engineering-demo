# Agentic Engineering Demo

A small backend app, "Suspended Messages", built to show how a human and AI agents can work together.

## How this project is built

This project is built with **agentic engineering**. AI agents write the code, but they don't work alone: a human makes the decisions, and a pipeline checks the result.

1. **A human decides.** The scope, the acceptance criteria, the specs and the architecture are approved by a human before any app code is written.
2. **Specs become tests.** Each acceptance criterion is written as Gherkin scenarios. A generator turns them into tests without AI, so the same spec always gives the same tests.
3. **The tests use the real app.** They start it with Docker Compose and check what it really does.
4. **Other agents check the work.** Agents that did not write the code review and verify it.
5. **A human decides about the merge.**

The workflow comes from the open source [engineer](https://github.com/swingerman/engineer) plugin for Claude Code.

The project rules are in `CHARTER.md`. Each feature has its criteria, specs, plan and review notes in `features/`.

## The app

"Suspended Messages" is a backend demo based on the "suspended coffee" idea. Some users donate, and other users get message quota from those donations.

You need Docker.

## Start

    cp .env.example .env
    docker compose up --detach --build --wait
    docker compose exec api alembic upgrade head

- Health check: http://localhost:8000/health
- API docs: http://localhost:8000/docs

The second command starts everything. The third command updates the database structure. It never runs by itself.

## Change the code

The containers use the code in your folder, so you do not need a new build:

- `app/`: the API restarts by itself when you save a file.
- Background jobs: run `docker compose restart worker beat`.
- A new migration: run `docker compose exec api alembic upgrade head`.
- A new library in `pyproject.toml`: run the start command again. This needs a new build.

## Register a user

    curl -X POST http://localhost:8000/users -H "Content-Type: application/json" -d '{"username": "ayse"}'

The answer has the user ID and the username.

## Stop

    docker compose down

Your data stays. To delete the data too, add `--volumes`.

## Send a test job

    docker compose exec worker celery -A app.tasks.celery_app call test_job
    docker compose logs worker

## Tests

    docker compose run --rm --build tests     # unit tests
    ./run-acceptance-tests.sh                 # acceptance tests, uses its own containers
