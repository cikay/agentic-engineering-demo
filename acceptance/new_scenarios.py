"""Run the new and changed scenarios on the app from the base branch.

The base branch is the branch that the pull request goes into. Two rules:
- Every new or changed scenario must fail there. If it passes, it does not check the new code.
- Every new Then function must fail there at least once. If it never fails, it may be empty.

Usage: python -m acceptance.new_scenarios [BASE]     (default: origin/main)

It works in a temporary copy of the project: app/ and migrations/ come from the base branch,
everything else comes from your folder. The migration files in migrations/versions/ are yours
too. Without the new tables, a test would stop in its setup, before it checks anything.
"""

import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

from acceptance.check import main as check_specs
from acceptance.dae_gherkin import parse_spec
from acceptance.generator import cases, generate
from acceptance.handlers import STEPS

ROOT = Path(__file__).resolve().parent.parent
OLD_CODE = ("app", "migrations")
MIGRATIONS = "migrations/versions"
START_APP = """
from acceptance.world import World
try:
    World().shared_app()
finally:
    World().remove_app()
"""
# For pytest: a test that fails is correct, and a test that passes is an error.
MUST_FAIL = "\n\npytestmark = pytest.mark.xfail(strict=True)\n"
# After a failed step, the test continues with the next step, so that every Then runs.
# Each parallel group saves the sentences of its failed steps in its own file.
CONFTEST = """
import os
from pathlib import Path

import pytest

from acceptance import handlers

GROUP = os.environ.get("PYTEST_XDIST_WORKER", "main")
FAILED_STEPS = Path(__file__).with_name(f"failed_steps_{GROUP}.txt")
normal_run_step = handlers.run_step
errors = []


def run_step(world, source, text):
    try:
        normal_run_step(world, source, text)
    except AssertionError as error:
        errors.append(str(error).removeprefix(source))
        with FAILED_STEPS.open("a", encoding="utf-8") as file:
            file.write(text + "\\n")


handlers.run_step = run_step  # the generated tests import this one


@pytest.hookimpl(wrapper=True)
def pytest_pyfunc_call(pyfuncitem):
    errors.clear()
    result = yield
    if errors:
        raise AssertionError(pyfuncitem.function.__doc__ + "".join(errors))
    return result


# pytest calls this after each test. It adds the scenario, the steps and the errors to the output.
@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if call.when == "call" and call.excinfo:  # the test failed, as it should
        report.wasxfail = str(call.excinfo.value)  # pytest prints this text after XFAIL
    elif report.failed:  # the test passed, which is wrong
        report.longrepr = f"{item.function.__doc__}\\n  every step passed without the new code"
    return report
"""
PRINT_PATTERNS = """
import json
from acceptance.handlers import STEPS, load_steps
load_steps()
print(json.dumps([pattern.pattern for pattern, _ in STEPS]))
"""
# Own containers and ports, so that this never touches the full test run.
SETTINGS = {
    "ACCEPTANCE_PROJECT": "suspended_messages_new_scenarios",
    "ACCEPTANCE_API_PORT": "18100",
}


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout


def old_cases(commit: str) -> set[tuple[str, tuple[str, ...]]]:
    """The label and steps of every test on the base branch."""
    found = set()
    for path in git("ls-tree", "-r", "--name-only", commit, "features").decode().splitlines():
        if path.endswith("/spec.md"):
            ir = parse_spec(git("show", f"{commit}:{path}").decode())
            found |= {(label, tuple(steps)) for _, label, steps in cases(ir)}
    return found


def new_tests(ir: dict, old: set[tuple[str, tuple[str, ...]]]) -> list[str]:
    """The names of the tests that are not on the base branch."""
    names = []
    for name, label, steps in cases(ir):
        if (label, tuple(steps)) not in old:
            names.append(name)
    return names


def old_patterns(commit: str) -> set[str]:
    """The pattern of every step function on the base branch."""
    with tempfile.TemporaryDirectory() as folder:
        with tarfile.open(fileobj=io.BytesIO(git("archive", commit, "acceptance"))) as old_code:
            old_code.extractall(folder, filter="data")
        result = run_python(Path(folder), "-c", PRINT_PATTERNS)
    if result.returncode != 0:
        sys.exit(f"{result.stdout}\nCould not load the step functions of the base branch.")
    return set(json.loads(result.stdout))


def find_function(text: str) -> tuple[str, str]:
    """The name and the pattern of the function that runs this sentence."""
    return next((func.__name__, p.pattern) for p, func in STEPS if p.fullmatch(text))


def then_functions(ir: dict, old: set[tuple[str, tuple[str, ...]]]) -> dict[tuple[str, str], set]:
    """The Then functions in the new tests, and the names of the scenarios that use them."""
    found: dict[tuple[str, str], set] = {}
    for scenario in ir["scenarios"]:
        lines = ir["background"] + scenario["steps"]
        only_this_scenario = {**ir, "scenarios": [scenario]}
        for _, label, texts in cases(only_this_scenario):
            if (label, tuple(texts)) in old:
                continue
            keyword = None
            for line, text in zip(lines, texts, strict=True):
                if line["keyword"] != "And":  # an And line has the type of the line before it
                    keyword = line["keyword"]
                if keyword == "Then":
                    found.setdefault(find_function(text), set()).add(scenario["name"])
    return found


def failed_functions(copy: Path) -> set[tuple[str, str]]:
    """Every function that failed at least once, from the files of all parallel groups."""
    files = copy.glob("failed_steps_*.txt")
    texts = {text for file in files for text in file.read_text(encoding="utf-8").splitlines()}
    return {find_function(text) for text in texts}


def copy_project(commit: str, copy: Path) -> None:
    files = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").decode()
    for name in filter(None, files.split("\0")):
        if (ROOT / name).is_file() and Path(name).parts[0] not in OLD_CODE:
            (copy / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, copy / name)
    with tarfile.open(fileobj=io.BytesIO(git("archive", commit, *OLD_CODE))) as old_code:
        old_code.extractall(copy, filter="data")
    shutil.rmtree(copy / MIGRATIONS, ignore_errors=True)
    shutil.copytree(ROOT / MIGRATIONS, copy / MIGRATIONS)


def run_python(copy: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, *args],
        cwd=copy,
        env={**SETTINGS, **os.environ},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )


def run_tests(copy: Path, new: dict[str, list[str]]) -> int:
    """Run the new tests of each spec. Returns the exit code of pytest: 0 if every one fails."""
    (copy / "conftest.py").write_text(CONFTEST, encoding="utf-8")
    tests = []
    for spec_path, names in new.items():
        feature = Path(spec_path).parent.name.replace("-", "_")
        file = f"test_{feature}.py"
        ir = parse_spec((copy / spec_path).read_text(encoding="utf-8"))
        (copy / file).write_text(generate(ir, spec_path) + MUST_FAIL, encoding="utf-8")
        tests += [f"{file}::{name}" for name in names]

    groups = str(min(4, len(tests)))
    result = run_python(copy, "-m", "pytest", "-n", groups, "--dist", "worksteal", "-rxf", *tests)
    print(result.stdout)
    return result.returncode


def main(args: list[str]) -> int:
    commit = git("merge-base", args[0] if args else "origin/main", "HEAD").decode().strip()
    specs = sorted(str(path.relative_to(ROOT)) for path in ROOT.glob("features/*/spec.md"))
    if check_specs(specs):
        return 1

    old = old_cases(commit)
    known = old_patterns(commit)
    new = {}
    new_thens: dict[tuple[str, str], list[str]] = {}
    for path in specs:
        ir = parse_spec((ROOT / path).read_text(encoding="utf-8"))
        names = new_tests(ir, old)
        if names:
            new[path] = names
        for (name, pattern), scenarios in then_functions(ir, old).items():
            if pattern not in known:
                lines = [f"{path}: {scenario}" for scenario in sorted(scenarios)]
                new_thens.setdefault((name, pattern), []).extend(lines)
    if not new:
        print("No new scenarios.")
        return 0

    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder).resolve()
        copy_project(commit, copy)
        start = run_python(copy, "-c", START_APP)
        if start.returncode != 0:
            print(start.stdout)
            print("The old app does not start, or a migration failed. No tests were run.")
            return 1
        result = run_tests(copy, new)
        if result not in (0, 1):  # 0: every test failed, 1: a test passed
            print("pytest stopped with an error, so there is no result.")
            return 1
        never_failed = sorted(new_thens.keys() - failed_functions(copy))

    if result == 1:
        print("FAILED means: this test passes without the new code, so it does not check it.")
    for name, pattern in never_failed:
        print(f"This new Then function never fails without the new code: {name}")
        print(f"  sentence: {pattern}")
        print("  used in:", *new_thens[name, pattern], sep="\n    ")
    if result == 1 or never_failed:
        return 1
    print("All new tests fail without the new code, as they should.")
    print(f"Each of the {len(new_thens)} new Then functions fails at least once.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
