"""Tests for the spec check. Run: .venv/bin/python -m pytest acceptance"""

import pytest

from acceptance.check import check_spec

GOOD = """# Title
Normal text is fine here.

Feature: Demo

@AC-1
Scenario Outline: Stop a part
  Given the app is running
  When <part> stops
  Then the health check says the app is unhealthy

  Examples:
    | part  |
    | Redis |
"""


def test_good_spec_has_no_problems():
    assert check_spec(GOOD, "spec.md") == []


@pytest.mark.parametrize(
    ("old", "new", "expected"),
    [
        ("  When ", "  Whenn ", 'Did you mean "When"?'),
        ("  When ", "  But ", "I do not know this line"),
        ("  Examples:", "  Exmples:", 'Did you mean "Examples"?'),
        ("the app is running", "the app is flying", "0 handlers match"),
        ("| part  |", "| other |", "no example value for <part>"),
        ("Feature: Demo", "Demo", "no 'Feature:' declaration"),
        ("  Examples:\n", "", "table row outside Examples"),
    ],
)
def test_problem_is_reported(old, new, expected):
    assert old in GOOD
    assert expected in "\n".join(check_spec(GOOD.replace(old, new), "spec.md"))


def test_scenario_typo_is_reported():
    text = GOOD + "\nScenaro: Two\n  Given the app is running\n"
    assert 'Did you mean "Scenario"?' in "\n".join(check_spec(text, "spec.md"))


def test_spec_without_scenarios_is_reported():
    assert check_spec("Feature: Demo\n", "spec.md") == ["the spec has no scenarios"]
