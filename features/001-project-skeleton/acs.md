---
ac_count: 7
high_priority_count: 5
discovered: 2026-12-24
---

# Acceptance criteria: project skeleton

"Developer" means a person who runs the demo on their own computer.

## AC-1: Start the whole app with one command

Priority: high
Type: happy path

A developer who has the code and the example settings can start every part of the app with one command. The parts are the API, PostgreSQL, Redis, the background worker and the scheduler.

## AC-2: See that the app is healthy

Priority: high
Type: happy path

When every part works, the health check says the app is healthy. It shows a separate result for PostgreSQL, Redis and the background worker.

## AC-3: The worker runs a job

Priority: high
Type: happy path

When a developer sends the test job, the background worker runs it, and the developer can see that it finished.

## AC-4: The scheduler starts a job by itself

Priority: medium
Type: happy path

While the app runs, the scheduler starts the test job on a schedule. The developer does nothing, and can see that the job ran.

## AC-5: See which part is down

Priority: high
Type: error

When PostgreSQL, Redis or the background worker stops while the app runs, the health check still answers. It says the app is unhealthy and names the part that is down. The worker gets its jobs through Redis, so when Redis is down, the worker can be shown as down too.

## AC-6: Update the database structure with a separate command

Priority: high
Type: happy path

The developer updates the database structure with one separate command. Starting the app does not change the structure. Running the command again when everything is up to date changes nothing and gives no error.

## AC-7: Data stays after a restart

Priority: medium
Type: data lifecycle

Data saved in PostgreSQL is still there after the developer stops the app and starts it again.

## Out of scope

The user did not select these:

- The app becomes healthy again without a restart after a part comes back.
- The health check answers within a fixed time when a part is down.
- A clear error that names a missing setting at start.
