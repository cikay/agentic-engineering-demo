"""Turn a spec IR (.build/spec.json) into a pytest file.

Usage: python -m acceptance.generator SPEC_JSON SPEC_MD OUT_PY
"""

import json
import re
import sys


def fill(text: str, row: dict[str, str]) -> str:
    return re.sub(r"<([A-Za-z0-9_]+)>", lambda m: row[m.group(1)], text)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def generate(ir: dict, spec_path: str) -> str:
    lines = [
        f'"""Generated from {spec_path}. Do not edit."""',
        "",
        "import pytest",
        "",
        "from acceptance.handlers import run_step",
        "from acceptance.world import World",
        "",
        "",
        '@pytest.fixture(scope="session", autouse=True)',
        "def clean_start_and_end():",
        "    # A stopped test run can leave containers. Another file may already use the app.",
        "    if not World.shared_app_is_running:",
        "        World().remove_app()",
        "    yield",
        "    World().remove_app()",
        "",
        "",
        "@pytest.fixture",
        "def world():",
        "    world = World()",
        "    yield world",
        "    world.finish()",
    ]
    number = 0
    for scenario in ir["scenarios"]:
        for row in scenario["examples"] or [{}]:
            number += 1
            label = scenario["name"]
            if row:
                label += " (" + ", ".join(f"{k}={v}" for k, v in row.items()) + ")"
            source = f"{spec_path}: {label}"
            lines += ["", "", f"def test_{number:02d}_{slug(label)}(world):"]
            for step in ir["background"] + scenario["steps"]:
                text = fill(step["text"], row)
                lines.append(f"    run_step(world, {source!r}, {text!r})")
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 3
    spec_json, spec_md, out_py = argv
    with open(spec_json, encoding="utf-8") as fh:
        ir = json.load(fh)
    with open(out_py, "w", encoding="utf-8") as fh:
        fh.write(generate(ir, spec_md))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
