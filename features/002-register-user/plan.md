---
slug: register-user
checkpoint: 4
plan_status: approved
created: 2026-12-25
---

# Architecture plan: register a user

**Goal:** a person registers with a username and gets a user ID. All 20 new acceptance tests pass.

## Request and answers

`POST /users` with `{"username": "ayse"}`

| Case | Status | Answer |
|---|---|---|
| Accepted | 201 | `{"id": "<uuid>", "username": "ayse"}` |
| Already taken | 409 | `{"detail": "this username is already taken"}` |
| Not allowed or missing | 422 | `{"detail": "a username has 3 to 30 characters, starts with a letter, and uses only lowercase letters a to z, digits and _"}` |

## Files
- `app/domain/users.py`: the username rule and the two errors.
- `app/repositories/users.py`: the `users` table and saving a user.
- `app/services/users.py`: checks the rule, then saves the user.
- `app/api/users.py`: the request and the answers.
- `migrations/versions/0002_users.py`: creates the `users` table with `id` and `username`.

## Main choices
- PostgreSQL makes sure that each username is unique, with a unique constraint. A check in Python first would fail when two people register at the same moment.
- The user ID is a random UUID. Numbers like 1, 2, 3 would be easy to guess. This is still not real security.
- If PostgreSQL is down, the request fails with status 500. There is no retry.

## Order of work
1. Unit tests, then the code.
2. All checks: unit tests, acceptance tests, `ruff` and the layer check.
3. Review and verification by an independent agent.

## Not in this plan
- Quota calculation at registration. It comes with the feature `calculate-quota`.

## Test strategy
- Acceptance tests run against the real app in Docker Compose.
- Unit tests use a real PostgreSQL, in a separate database with a name that ends in `_test`. They never clear the developer's data.

## Charter check
- All charter rules are followed. No amendments are needed.
- The charter asks for human review of every migration. The user reviews `0002_users.py` in the pull request.
