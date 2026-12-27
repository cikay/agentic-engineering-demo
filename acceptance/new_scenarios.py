"""Run the new and changed scenarios on the app from main. Every one must fail.

A new scenario that passes without the new code does not check the new code.

Usage: python -m acceptance.new_scenarios [BRANCH]     (default: origin/main)

It works in a temporary copy of the project: app/ and migrations/ come from the branch,
everything else comes from your folder. The migration files in migrations/versions/ are yours
too. Without the new tables, a test would stop in its setup, before it checks anything.
"""

import io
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
# pytest calls this after each test. It adds the scenario, the step and the error to the output.
CONFTEST = """
import pytest


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if call.when == "call" and call.excinfo:  # the test failed, as it should
        report.wasxfail = str(call.excinfo.value)  # pytest prints this text after XFAIL
    elif report.failed:  # the test passed, which is wrong
        report.longrepr = f"{item.function.__doc__}\\n  every step passed without the new code"
    return report
"""
# Own containers and ports, so that this never touches the full test run.
SETTINGS = {
    "ACCEPTANCE_PROJECT": "suspended_messages_new_scenarios",
    "ACCEPTANCE_API_PORT": "18100",
}


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, stdout=subprocess.PIPE).stdout


def old_cases(commit: str) -> set[tuple[str, tuple[str, ...]]]:
    """The label and steps of every test on main."""
    found = set()
    for path in git("ls-tree", "-r", "--name-only", commit, "features").decode().splitlines():
        if path.endswith("/spec.md"):
            ir = parse_spec(git("show", f"{commit}:{path}").decode())
            found |= {(label, tuple(steps)) for _, label, steps in cases(ir)}
    return found


def new_tests(ir: dict, old: set[tuple[str, tuple[str, ...]]]) -> list[str]:
    """The names of the tests that are not on main."""
    names = []
    for name, label, steps in cases(ir):
        if (label, tuple(steps)) not in old:
            names.append(name)
    return names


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
    """Run the new tests of each spec. Returns 0 if every one fails."""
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
    new = {}
    for path in specs:
        names = new_tests(parse_spec((ROOT / path).read_text(encoding="utf-8")), old)
        if names:
            new[path] = names
    if not new:
        print("No new scenarios.")
        return 0

    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder).resolve()
        copy_project(commit, copy)
        start = run_python(copy, "-c", START_APP)
        if start.returncode != 0:
            print(start.stdout)
            print("The app from main does not start, or a migration failed. No tests were run.")
            return 1
        if run_tests(copy, new) != 0:
            print("FAILED means: this test passes without the new code, so it does not check it.")
            return 1
    print("All new tests fail without the new code, as they should.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
