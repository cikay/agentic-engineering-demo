---
slug: send-message
checkpoint: 4
plan_status: approved
created: 2026-12-30
---

# Plan: send a message within the quota

**Goal:** all 27 new acceptance tests pass. The answers are the ones in `acceptance/steps/messages.py`.

## New files
- `app/domain/messages.py`: the entity `MessageEntity`, the text rule, the quota formula, `Usage` (the numbers that the formula needs), and the errors `MessageNotAllowed` and `LimitReached`.
- `app/repositories/messages.py`: the table `messages`, and `MessageRepository`, which reads and saves the data. It gets the database session.
- `app/repositories/unit_of_work.py`: `UnitOfWork` commits the changes of all repositories that use the same session.
- `app/services/messages.py`: the use case `SendMessageUseCase`. It decides if the message is allowed, and commits at the end.
- `app/domain/factories.py`, `app/repositories/factories.py`, `app/services/factories.py`: create the entity, the repository, the unit of work and the use case.
- `app/composition.py`: opens one session for each request and connects the use case to the repository and the unit of work.
- `app/api/messages.py`: `POST /messages`.
- `migrations/versions/0004_messages.py`: creates the table.

## Changed files
- `CHARTER.md` and `.engineer/manifest.yml`: the new composition layer, and the names "use case" and "entity". The folder names stay.
- `app/main.py` and `migrations/env.py` load the new files.
- `uuid_or_none` moves from `app/api/donations.py` to `app/api/shared.py`, because two files need it now.
- `UserNotFound` moves from `app/domain/donations.py` to `app/domain/users.py`, for the same reason.

## Table `messages`
- `id` (UUID), `user_id` (belongs to `users`), `text` (at most 500 characters), `created_at` (with time zone, set by PostgreSQL, with an index).

## One transaction for each message
1. Check that the user exists. If not: `this user does not exist`.
2. Lock the pool row (`SELECT ... FOR UPDATE`). Other messages wait here, so they are handled one by one.
3. Count the users, all messages of today, and the messages of this user today.
4. Calculate `remaining_quota`. If it is less than 0.2: `you hit your limit`, and nothing is saved.
5. Save the message and take 0.2 from the pool.
6. Commit. This also releases the lock. After an error there is no commit, and closing the session releases the lock.

## Main choices
- **The formula is in the domain layer**, written like in the charter: `daily_quota`, `remaining_quota` and `COST_PER_MESSAGE`.
- **The use case makes the decision, the repository only reads and saves.** The use case gets the repository and the unit of work, never the session, so it has no SQLAlchemy code.
- **The use case commits, through the unit of work.** FastAPI can send the answer before it closes the session, so the commit must come before the answer.
- **Users and donations keep the old structure.** They can change later, in their own branch.
- **Decimal, not float.** With float, 1 - 0.8 is a little less than 0.2, and the fifth message would be refused by mistake.
- **"Today" comes from PostgreSQL**, in UTC, so all API processes use the same clock.
- **All messages wait for the same row.** This is simple and correct, but limits how many messages per second the app can handle. That is fine for a demo.
- **Order of errors:** first the text, then the user ID, then the limit.
- **Donations also wait for the lock**, because they change the same row. They need no new code.

## Not in this plan
- A text with a character that PostgreSQL can't save gives an error 500, and nothing is saved. Examples are the "null" character and half of an emoji (`"\ud800"`). Normal emojis work.
- A message that waits for the lock exactly at midnight (UTC) can be refused by mistake, because its "today" is still the old day but it also counts messages of the new day. This is very rare, and no user can send too many messages because of it.
- Redis cache and Celery jobs. This feature does not need them.

## Order of work
1. The code. The acceptance tests exist already and fail at first.
2. The user reviews the code and the migration before the commit.
3. The code review, and after that the verification by an independent agent. Each one is its own step.

## Test strategy
- Acceptance tests run against the real app in Docker Compose. There are no unit tests, as the charter says.

## Charter check
- All charter rules are followed. The quota rule changed in this feature, before the plan. The layers changed during the code step.
