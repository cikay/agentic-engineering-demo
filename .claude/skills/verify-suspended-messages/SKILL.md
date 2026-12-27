---
name: verify-suspended-messages
description: Launch Suspended Messages, use it like a developer would, and capture evidence that a feature works. Used by CP7 verify and /engineer:fix. Triggers - "verify suspended messages", "run the real app", "prove it works".
---

# verify-suspended-messages

Run all commands from the project folder. They use their own Compose project
(`suspended_messages_verify`) and port 18020, so the developer's own containers
and data are not touched. Never use the default project here.

## Launch

```bash
API_PORT=18020 docker compose -p suspended_messages_verify --env-file .env.example up --detach --build --wait
```

## Doctor

Exits with 0 only when every part is up. It waits up to 30 seconds for the worker.
If it fails, read the logs, stop, and report. Do not continue with an unhealthy app.

```bash
curl -fsS --retry 15 --retry-delay 2 --retry-all-errors --max-time 10 http://localhost:18020/health
```

If it fails: `docker compose -p suspended_messages_verify --env-file .env.example logs`

## Drive

HTTP example, the health check with its status code:

```bash
curl -sS --max-time 10 -w '\nHTTP %{http_code}\n' http://localhost:18020/health
```

Command example, update the database structure and show the version:

```bash
docker compose -p suspended_messages_verify --env-file .env.example exec -T api alembic upgrade head
docker compose -p suspended_messages_verify --env-file .env.example exec -T api alembic current
```

Background job example, send a test job and wait up to 10 seconds for it:

```bash
job=$(docker compose -p suspended_messages_verify --env-file .env.example exec -T worker celery -A app.tasks.celery_app call test_job)
for _ in $(seq 10); do
  docker compose -p suspended_messages_verify --env-file .env.example logs --no-color worker | grep -F "test_job[$job] succeeded" && break
  sleep 1
done
docker compose -p suspended_messages_verify --env-file .env.example logs --no-color worker | grep -qF "test_job[$job] succeeded"
```

Failure example, stop a part and check that it is named. Do this last:

```bash
docker compose -p suspended_messages_verify --env-file .env.example stop redis
curl -sS --max-time 30 -w '\nHTTP %{http_code}\n' http://localhost:18020/health
```

## Evidence

Write the commands and their real output to `features/<slug>/evidence/run-<timestamp>.log`.
For a fix, use `<fix-dir>/evidence/`. An empty file means that the run failed.

## Cleanup

Always do this, also after a failure:

```bash
docker compose -p suspended_messages_verify --env-file .env.example down --volumes
```

## Feature map

| Feature | How to reach it | What working looks like |
|---|---|---|
| project-skeleton | `GET /health` | HTTP 200, `"status":"healthy"`, and `up` for postgresql, redis and worker |
| project-skeleton | `GET /health` with Redis stopped | HTTP 503, `"status":"unhealthy"`, and `"redis":"down"` |
| project-skeleton | `alembic upgrade head`, then `alembic current` | The newest file in `migrations/versions/`, for example `0003 (head)` |
| project-skeleton | `celery call test_job` | The worker log shows `test_job[<id>] succeeded` |
| register-user | After `alembic upgrade head`: `POST /users` with `{"username": "ayse"}` | HTTP 201 with `id` and `username` |
| register-user | The same request again | HTTP 409, `this username is already taken` |
| register-user | `POST /users` with `{"username": "Ayse"}` | HTTP 422, the error explains the username rule |
| donate-to-pool | After `alembic upgrade head`, before any donation: `GET /pool` | HTTP 200, `{"amount":"0.00"}` |
| donate-to-pool | `POST /donations` with `{"user_id": "<id from POST /users>", "amount": "50"}` | HTTP 201 with `id` and `"amount":"50.00"`. `GET /pool` then shows `50.00` |
| donate-to-pool | `GET /donations` | HTTP 200, the newest donation first, with `id`, `username`, `amount` and `created_at` |
| donate-to-pool | `POST /donations` with `"amount": "0"` | HTTP 422, the error explains the amount rule |
| donate-to-pool | `POST /donations` with the number `50` as the amount | HTTP 422, `an amount must be text` |
| donate-to-pool | `POST /donations` with `"user_id": "abc"` | HTTP 404, `this user does not exist` |
