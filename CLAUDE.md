# Suspended Messages

Project rules are in `CHARTER.md`. Features are in `features/NNN-slug/`.

## Workflow

Follow the engineer workflow one step at a time: feature and criteria, specs, test functions, plan, code, review, verification.

- Each step has its own review and its own commit. Never put two steps into one approval.
- Do not start the next step before the user approves the current one. After the approval, start it without asking.
- Do not add steps that are not in the workflow. If one seems useful, ask first.
- Never commit or push without a yes from the user for that commit or push.

## Unit Tests

Run them in Docker, because the app uses Python 3.13: `docker compose run --rm --build tests`. They need a `.env` file, see `README.md`.

## Acceptance Tests

Acceptance specs are `spec.md` files (Gherkin) in each feature folder.

    spec.md -> acceptance/dae_gherkin.py -> .build/spec.json -> acceptance/generator.py -> .build/generated/test_*.py

Run everything: `./run-acceptance-tests.sh`. Extra arguments go to pytest, for example `-k worker`.
The tests run in 4 parallel groups, each with its own Compose project and port (18000 to 18003). Use `-n 0` to run them one after another. Do not start the script twice at the same time.

`./run-new-scenarios.sh` runs only the new and changed scenarios, on `app/` from the base branch (default: `origin/main`). The migration files in `migrations/versions/` are from your branch, so that the new tables exist. Every one must fail, and every new `Then` function must fail at least once. After a failed step, the test continues with the next step, only in this run. GitHub Actions runs it before the full tests.

- `acceptance/new_scenarios.py`: finds these scenarios, runs them in a temporary copy, and checks the results.
- `acceptance/generator.py`: turns scenarios into test functions. It should rarely change.
- `acceptance/steps/`: one file per feature, with one function per step sentence. The comment at the top lists what the app must provide.
- `acceptance/handlers.py`: finds and runs the function for a sentence. It loads every file in `steps/`.
- `acceptance/world.py`: general tools only (run the app, send requests, run SQL). Do not add feature code here.
- For normal features, start with `world.shared_app()` in the first step: the app starts once per group, and the migrations run down and up before each test. Use `world.fresh_app()` only for tests that start or stop parts.
- `acceptance/check.py`: runs first. It stops the run if a spec line is unknown or a step has no handler. Its own tests: `.venv/bin/python -m pytest acceptance`.
- `acceptance/dae_gherkin.py`: copy of the parser from the engineer plugin 0.52.0. Do not edit it.

### Rules

- Never change a `spec.md` without explicit permission from the user.
- Never edit generated tests. Run the pipeline again instead.
- `.build/` is not committed.
- On a failure, report the `spec.md` and the scenario name.
- Before a push, ask the user whether to run the full acceptance tests.
- Use only `Given`, `When`, `Then` and `And` for steps. After the first scenario, do not write normal text in a `spec.md`. The check reports both.
