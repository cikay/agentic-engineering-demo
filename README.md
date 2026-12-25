# Suspended Messages

A backend demo based on the "suspended coffee" idea. Some users donate, and other users get message quota from those donations.

You need Docker.

## Start

    cp .env.example .env
    docker compose up --detach --build --wait
    docker compose exec api alembic upgrade head

- Health check: http://localhost:8000/health
- API docs: http://localhost:8000/docs

The second command starts everything. The third command updates the database structure. It never runs by itself.

## Stop

    docker compose down

Your data stays. To delete the data too, add `--volumes`.

## Send a test job

    docker compose exec worker celery -A app.tasks.celery_app call test_job
    docker compose logs worker

## Tests

    docker compose run --rm --build tests     # unit tests
    ./run-acceptance-tests.sh                 # acceptance tests, uses its own containers
