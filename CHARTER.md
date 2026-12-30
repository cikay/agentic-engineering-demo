# Charter: Suspended Messages

Status: **Approved** on 2026-12-24

A backend demo based on the "suspended coffee" idea. Some users donate. Other users get message quota from those donations.

## 1. Methodology

- We use DAE with acceptance tests first: requirements, then specs, then code.
- Every feature has its own folder in `features/`.
- Code is not finished until its acceptance tests pass.

## 2. Architecture

Stack: Python, FastAPI, SQLAlchemy, PostgreSQL, Redis, Celery, Docker Compose.

The code has six layers. Each layer may use only the layers listed for it.

| Layer | Folder | Job | May use |
|---|---|---|---|
| API | `app/api/` | HTTP routes, input checks, error responses | composition, use cases, entities |
| Tasks | `app/tasks/` | Celery background and scheduled jobs | composition, use cases, entities |
| Composition | `app/composition.py` | Opens the database session and connects the use cases to the repositories | use cases, repositories |
| Use cases | `app/services/` | The steps of each action: donate, send message | repositories, entities |
| Repositories | `app/repositories/` | PostgreSQL and Redis access | entities |
| Entities | `app/domain/` | Entities, business rules and errors | nothing |

`app/main.py` starts the API and may import all layers.

Each of the folders `app/services/`, `app/repositories/` and `app/domain/` has a `factories.py`. It creates the use cases, repositories or entities. Only the send message feature uses this structure now. Users and donations still have the old structure.

Data rules:

- PostgreSQL is the source of truth for donations, the pool, and messages.
- Redis is a cache, for example for the current pool amount, and the message broker for Celery. If Redis loses its data, waiting jobs can be lost, but no donation, pool or message data is lost.
- Celery Beat starts the scheduled jobs. It uses UTC.
- Counting today's messages, calculating and checking the quota, saving the new message, and taking 0.2 from the pool happen in one database transaction. Two requests at the same time must never pass the check for the same last message.
- The quota is never saved. The app calculates it when a user sends a message.
- The shared pool can never go below zero.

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

    cost_per_message = 0.2
    daily_quota      = (pool amount + cost_per_message * all messages sent today) / (number of users * 30)
    remaining_quota  = daily_quota - cost_per_message * messages this user sent today

- Both are amounts of money, and both are calculated each time a user sends a message, before the new message is saved. `daily_quota` is the same for all users. `remaining_quota` is for one user.
- A message is allowed if `remaining_quota` is at least `cost_per_message`. If not, the user gets the error `you hit your limit`.
- "All messages sent today" means the messages of all users. Each one already took 0.2 from the pool. Adding this money back keeps the quota the same when users send messages.
- A donation or a new user changes `daily_quota` immediately.
- Example: the pool has 3,000, there are 10 users, and nobody sent a message today. `daily_quota` is 3,000 / (10 * 30) = 10, so each user can send 10 / 0.2 = 50 messages per day.
- Each sent message takes 0.2 from the pool, because 1 unit pays for 5 messages.
- The amounts are not rounded. Money that is not enough for a whole message is not used.
- "Number of users" means all registered users, donors too.
- The count starts from zero each day. Unused messages do not carry over.
- Example: with 60 in the pool and 2 users, `daily_quota` is 1, enough for 5 messages. One user sent 4 messages today. A third user registers and `daily_quota` becomes 0.666..., enough for 3 messages. The `remaining_quota` of the first user is 0.666... - 0.8, which is below zero, so they cannot send more today. They can send again tomorrow, or today if a donation raises `daily_quota` to at least 1.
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
