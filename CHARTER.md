# Charter: Suspended Messages

Status: **Approved** on 2026-12-24

A backend demo based on the "suspended coffee" idea. Some users donate. Other users get message quota from those donations.

## 1. Methodology

- We use DAE with acceptance tests first: requirements, then specs, then code.
- Every feature has its own folder in `features/`.
- Code is not finished until its acceptance tests pass.

## 2. Architecture

Stack: Python, FastAPI, SQLAlchemy, PostgreSQL, Redis, Celery, Docker Compose.

The code has five layers. Each layer may use only the layers listed for it.

| Layer | Folder | Job | May use |
|---|---|---|---|
| API | `app/api/` | HTTP routes, input checks, error responses | services, domain |
| Tasks | `app/tasks/` | Celery background and scheduled jobs | services, domain |
| Services | `app/services/` | Use cases: donate, get quota, send message | repositories, domain |
| Repositories | `app/repositories/` | PostgreSQL and Redis access | domain |
| Domain | `app/domain/` | Business rules and errors | nothing |

`app/main.py` connects the layers and may import all of them.

Data rules:

- PostgreSQL is the source of truth for donations, quota, and messages.
- Redis is a cache, for example for the current pool amount, and the message broker for Celery. If Redis loses its data, waiting jobs can be lost, but no donation, quota or message data is lost.
- Celery Beat starts the scheduled jobs, for example the daily quota calculation. It uses UTC.
- Counting today's messages, checking the quota, saving the new message, and taking 0.2 from the pool happen in one database transaction. Two requests at the same time must never pass the check for the same last message.
- Quota and the shared pool can never go below zero.

## 3. Conventions

- Type hints on all functions.
- `ruff` for formatting and linting. `pytest` for tests.
- File names use `snake_case`.
- Database changes go through Alembic migrations.
- Settings come from environment variables. Secrets are never committed.
- Small commits with a clear message.

## 4. Scope

In scope:

- A new user registers.
- A user donates fake money. The donation goes into a shared pool.
- All users get a daily message quota from the pool (see "Quota rule").
- A user with quota sends a message. The reply is always `your message is received`. The message counts toward today's messages, and the pool goes down by 0.2.
- A user without quota gets the error `you hit your limit`.

### Quota rule

    quota amount = (pool amount / number of users) / 30
    messages     = quota amount * 5

- Quota is calculated for all users once a day, each time a new user registers, and each time a donation is made.
- Example: the pool has 3,000 and there are 10 users. (3,000 / 10) / 30 = 10, so each user can send 50 messages per day.
- Each sent message takes 0.2 from the pool, because 1 unit pays for 5 messages.
- Messages are rounded down to a whole number, after multiplying by 5.
- "Number of users" means all registered users, donors too.
- When a user sends a message, the app counts the messages that user already sent today. If the count is smaller than the current quota, the message is allowed. If not, the user gets the error `you hit your limit`.
- The count starts from zero each day. Unused messages do not carry over.
- Example: the quota is 5 and a user sent 4 messages today. A new user registers and the quota becomes 3. The first user cannot send more today, because 4 is not smaller than 3. They can send again tomorrow, or today if a donation raises the quota above 4.
- A day starts at 00:00 UTC.

### Out of scope

- Real payments or a payment provider.
- Real message delivery or AI replies.
- A frontend.
- Real login. Requests carry a simple user ID. This is not secure and is only for the demo.
- Production deployment.

## 5. Agent team

- The human approves requirements, plans, and merges.
- One agent writes the code. A different, fresh agent verifies it.

## 6. Quality stance

- Acceptance tests cover every requirement.
- New features have acceptance tests only. Do not add unit tests.
- Tests for quota and donations run against real PostgreSQL, not SQLite or mocks.
- The "two requests at the same time" case must have a test.

## 7. Autonomy stance

Level: **low**.

- The agent asks the human at every main step.
- The agent never merges, pushes, or deploys by itself.
- Database migrations and quota logic always need human review.
