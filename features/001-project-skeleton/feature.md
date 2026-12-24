---
slug: project-skeleton
title: Project skeleton with FastAPI, PostgreSQL, Redis and Celery in Docker Compose
outcome: A developer can start the whole app with one Docker Compose command and see that the API, PostgreSQL, Redis and Celery work.
status: ready
autonomy_level: low
assignee: local
area: platform
created: 2026-12-24
branch: project-skeleton
roadmap_ref: project-skeleton
tracker_ref: local://project-skeleton
source_links:
  - CHARTER.md
validation_method: Start the app with Docker Compose, call the health check endpoint, and run the Celery test task
---

# Project skeleton

## Outcome

A developer can start the whole app with one Docker Compose command and see that the API, PostgreSQL, Redis and Celery work.

## Scope

In scope:

- FastAPI app with the five layers from the charter
- Docker Compose with the API, PostgreSQL, Redis, a Celery worker and Celery Beat
- Celery setup with Redis as the broker, and a small test task that shows the worker runs jobs
- Settings from environment variables, with a `.env.example` file
- SQLAlchemy connection and Alembic setup. Migrations run with a separate command, not at app start
- Health check endpoint that checks PostgreSQL, Redis and the Celery worker
- `pytest` and `ruff` setup

Out of scope:

- Users, donations, quota and messages, including their tables
- The daily quota job itself (part of `calculate-quota`)
- CI and deployment
