"""Find and run the function for each sentence in a spec.

The functions are in acceptance/steps/, one file per feature. Every file there is
loaded automatically.
"""

import importlib
import pkgutil
import re
from collections.abc import Callable
from functools import cache

from acceptance import steps
from acceptance.world import World

STEPS: list[tuple[re.Pattern, Callable]] = []


def step(pattern: str) -> Callable:
    """Connect a sentence to a function. Groups in the pattern become arguments."""

    def register(func: Callable) -> Callable:
        STEPS.append((re.compile(pattern), func))
        return func

    return register


@cache
def load_steps() -> None:
    for module in pkgutil.iter_modules(steps.__path__):
        importlib.import_module(f"{steps.__name__}.{module.name}")


def find_step(text: str) -> tuple[Callable, tuple[str, ...]]:
    load_steps()
    matches = [(f, m.groups()) for p, f in STEPS if (m := p.fullmatch(text))]
    assert len(matches) == 1, f"{len(matches)} handlers match the step: {text}"
    return matches[0]


def run_step(world: World, source: str, text: str) -> None:
    try:
        func, args = find_step(text)
        func(world, *args)
    except Exception as error:
        raise AssertionError(f"{source}\n  step: {text}\n  {error}") from error
