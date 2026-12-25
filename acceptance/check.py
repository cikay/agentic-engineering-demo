"""Check every spec before the tests run, so that no line is silently ignored.

Usage: python -m acceptance.check SPEC_MD...
"""

import difflib
import re
import sys

from acceptance.dae_gherkin import GherkinError, parse_spec
from acceptance.generator import fill, generate
from acceptance.handlers import find_step

STEP_WORDS = ("Given", "When", "Then", "And")
SECTIONS = ("Background:", "Scenario:", "Scenario Outline:", "Examples:")
TAGS = re.compile(r"@[\w-]+(\s+@[\w-]+)*")


def check_lines(text: str) -> list[str]:
    """Find lines that the parser would ignore after the first scenario or background."""
    problems = []
    started = in_examples = False
    for number, raw in enumerate(text.splitlines(), 1):
        line = re.sub(r"^#+\s*", "", raw.strip())
        if line.startswith(SECTIONS):
            started = True
            in_examples = line.startswith("Examples:")
        elif not started or not line or TAGS.fullmatch(line):
            continue
        elif line.startswith("|"):
            if not in_examples:
                problems.append(f'line {number}: table row outside Examples: "{line}"')
        elif line.split(" ", 1)[0] in STEP_WORDS:
            in_examples = False
        else:
            problem = f'line {number}: I do not know this line: "{line}"'
            words = [w.rstrip(":") for w in (*STEP_WORDS, *SECTIONS)]
            close = difflib.get_close_matches(re.split(r"[ :]", line)[0], words, 1)
            problems.append(problem + (f'. Did you mean "{close[0]}"?' if close else ""))
    return problems


def check_steps(ir: dict, spec_path: str) -> list[str]:
    """Check that each step has one handler and reaches the generated tests."""
    problems = []
    if not ir["scenarios"]:
        return ["the spec has no scenarios"]
    tests = calls = 0
    for scenario in ir["scenarios"]:
        name = scenario["name"]
        if not scenario["steps"]:
            problems.append(f'"{name}": the scenario has no steps')
        for row in scenario["examples"] or [{}]:
            tests += 1
            for step in ir["background"] + scenario["steps"]:
                calls += 1
                try:
                    find_step(fill(step["text"], row))
                except KeyError as error:
                    problems.append(f'"{name}": no example value for <{error.args[0]}>')
                except AssertionError as error:
                    problems.append(f'"{name}": {error}')
    if not problems:
        code = generate(ir, spec_path)
        found = (
            len(re.findall(r"^def test_", code, re.M)),
            len(re.findall(r"^    run_step\(", code, re.M)),
        )
        if found != (tests, calls):
            problems.append(f"expected {tests} tests and {calls} steps, generated {found}")
    return list(dict.fromkeys(problems))


def check_spec(text: str, spec_path: str) -> list[str]:
    problems = check_lines(text)
    try:
        ir = parse_spec(text)
    except GherkinError as error:
        return [*problems, str(error)]
    return problems + check_steps(ir, spec_path)


def main(paths: list[str]) -> int:
    failed = False
    for path in paths:
        with open(path, encoding="utf-8") as fh:
            problems = check_spec(fh.read(), path)
        if problems:
            failed = True
            print(f"{path}:", *problems, sep="\n  ", file=sys.stderr)
    if failed:
        print("The specs have problems. No tests were run.", file=sys.stderr)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
