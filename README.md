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

## Donate to the pool

Use the `id` from the answer above as the `user_id`. The amount is text.

    curl -X POST http://localhost:8000/donations -H "Content-Type: application/json" -d '{"user_id": "<id>", "amount": "50"}'
    curl http://localhost:8000/pool
    curl http://localhost:8000/donations

## Send a message

Use the `id` of a registered user as the `user_id`.

    curl -X POST http://localhost:8000/messages -H "Content-Type: application/json" -d '{"user_id": "<id>", "text": "Hello"}'

The answer is `your message is received`, and the pool goes down by 0.2. A user without quota gets the error `you hit your limit`. The quota rule is in `CHARTER.md`.

## Stop

    docker compose down

Your data stays. To delete the data too, add `--volumes`.

## Send a test job

    docker compose exec worker celery -A app.tasks.celery_app call test_job
    docker compose logs worker

## Tests

    docker compose run --rm --build tests     # unit tests
    ./run-acceptance-tests.sh                 # acceptance tests, uses its own containers
    ./run-new-scenarios.sh                    # new scenarios on the app without the new code, all must fail

### Checks on each pull request

GitHub Actions runs two steps:

1. **New and changed scenarios on the app from the base branch**, normally `main`. A failed step does not stop the test here. The migration files come from the pull request, so that the new tables exist. Two rules:
   - Every new or changed scenario must fail. A scenario that passes without the new code does not check it.
   - Every new `Then` function must fail at least once. A `Then` that never fails may be empty.
2. **All scenarios on the new code.** Every one must pass.

Limits of the first step:

- A `Then` that checks only the HTTP status, and not the value, is not found. It fails without the new code, so it looks correct. Only a `Then` that never fails is found. The only difference between these two pull requests is one `Then` function. In [the first](https://github.com/cikay/agentic-engineering-demo/pull/7) it is complete, and CI passes. In [the second](https://github.com/cikay/agentic-engineering-demo/pull/5) it is empty, and CI fails.
- Every error counts as a failure, not only a failed `assert`. Examples are a mistake in the test code, or a Docker problem after the start check.
- A scenario with only new wording, or a scenario or new `Then` function for something that already works, never fails on the base branch. The step then fails, and there is no exception for this yet.
- It compares only the scenarios in `spec.md`, not the test functions in `acceptance/steps/`. If only a test function changes, its scenario does not run on the base branch. A person must check that change in the review.
- It shows that a test fails without the new code. It does not show that the test finds every mistake in the new code.
