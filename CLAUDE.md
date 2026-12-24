# Suspended Messages

Project rules are in `CHARTER.md`. Features are in `features/NNN-slug/`.

## Acceptance Tests

Acceptance specs are `spec.md` files (Gherkin) in each feature folder.

    spec.md -> acceptance/dae_gherkin.py -> .build/spec.json -> acceptance/generator.py -> .build/generated/test_*.py

Run everything: `./run-acceptance-tests.sh`. Extra arguments go to pytest, for example `-k worker`.

- `acceptance/generator.py`: turns scenarios into test functions. It should rarely change.
- `acceptance/handlers.py`: one function per step sentence. The comment at the top lists what the app must provide.
- `acceptance/dae_gherkin.py`: copy of the parser from the engineer plugin 0.52.0. Do not edit it.

### Rules

- Never change a `spec.md` without explicit permission from the user.
- Never edit generated tests. Run the pipeline again instead.
- `.build/` is not committed.
- On a failure, report the `spec.md` and the scenario name.
- Before a push, ask the user whether to run the full acceptance tests.
- Use only `Given`, `When`, `Then` and `And` for steps. The parser silently ignores lines it does not know, such as `But` or a typo.
