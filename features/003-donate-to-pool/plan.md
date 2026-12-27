---
slug: donate-to-pool
checkpoint: 4
plan_status: approved
created: 2026-12-27
---

# Architecture plan: donate fake money to the pool

**Goal:** a registered user donates, and everyone can see the pool amount and the newest donations. All 26 new acceptance tests pass.

## Requests and answers

The body of `POST /donations` is `{"user_id": "<uuid>", "amount": "50"}`.

| Request | Case | Status | Answer |
|---|---|---|---|
| `POST /donations` | Accepted | 201 | `{"id": "<uuid>", "amount": "50.00"}` |
| `POST /donations` | Amount not allowed or missing | 422 | `{"detail": "an amount is more than 0 and at most 1,000,000, with at most 2 decimal places"}` |
| `POST /donations` | Amount is not text, for example `50` | 422 | `{"detail": "an amount must be text"}` |
| `POST /donations` | User ID unknown or missing | 404 | `{"detail": "this user does not exist"}` |
| `GET /pool` | Always | 200 | `{"amount": "50.00"}` |
| `GET /donations` | Always | 200 | `[{"id", "username", "amount", "created_at"}]`, the 50 newest first |

- If the amount and the user ID are both wrong, the answer is the amount error.
- Amounts are always text (`"50"`), in requests and in answers, so that no program changes `50.10` to an inexact number. A number (`50`) in a request is refused.

## Tables

| Table | Columns |
|---|---|
| `donations` | `id` (UUID), `user_id` (belongs to `users`), `amount` (12 digits, 2 of them decimals), `created_at` (with time zone, set by PostgreSQL, with an index) |
| `pool` | `id` (always 1), `amount` (18 digits, 2 of them decimals, never below 0) |

## Files
- `app/domain/donations.py`: the amount rule and the two errors.
- `app/repositories/donations.py`: the two tables, saving a donation, reading the pool and the list.
- `app/services/donations.py`: checks the amount, then saves the donation.
- `app/api/donations.py`: the three requests and their answers.
- `migrations/versions/0003_donations.py`: creates the two tables.
- Changed: `app/main.py` and `migrations/env.py` load the new files.

## Main choices
- **One transaction for each donation:** save the donation, then add the amount to the pool. If one part fails, nothing is saved.
- **PostgreSQL adds the amount:** `UPDATE pool SET amount = amount + 50`. If Python read the pool, added 50 and saved it, donations at the same time would be lost.
- **The pool has its own row.** It could also be the sum of all donations, but later each message takes 0.2 from it, and one row can be locked and checked.
- **The migration creates the pool row** with the amount 0. A donation only adds to it.
- **Decimal, not float,** for all amounts.
- **No Redis cache now.** The pool is one row, so reading it from PostgreSQL is fast. The charter allows a cache but does not require one.

## Order of work
1. The code. The acceptance tests exist already and fail at first.
2. All checks: acceptance tests, new scenarios on the app from `main`, `ruff` and the layer check.
3. Review and verification by an independent agent. It also checks the new CI step.

## Not in this plan
- Quota calculation after a donation. It comes with the feature `calculate-quota`.

## Test strategy
- Acceptance tests run against the real app in Docker Compose. There are no unit tests, as the charter says.

## Charter check
- All charter rules are followed. No amendments are needed.
- The charter asks for human review of every migration. The user reviews `0003_donations.py` before the commit.
