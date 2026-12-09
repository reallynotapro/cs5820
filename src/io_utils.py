"""Load and save problem instances as JSON.

Expected format::

    {
      "tests": [
        {"id": "t1", "runtime": 2.0, "covered_functions": ["f1", "f2"]},
        ...
      ],
      "changed_functions": ["f1", "f3"]
    }
"""
from __future__ import annotations

import json
from pathlib import Path

from .model import Instance, Test


def _names(value, what: str) -> frozenset:
    """JSON list of function names -> frozenset.

    A bare string is rejected: frozenset("abc") would silently become the three
    "functions" a, b and c.
    """
    if not isinstance(value, list):
        raise ValueError(f"{what} must be a list of function names")
    return frozenset(str(v) for v in value)


def instance_from_dict(data: dict) -> Instance:
    tests = []
    for t in data["tests"]:
        tid = str(t["id"])
        tests.append(Test(
            id=tid,
            runtime=float(t["runtime"]),
            covered_functions=_names(t.get("covered_functions", []),
                                     f"covered_functions of test {tid!r}"),
        ))
    return Instance(tests=tests,
                    changed_functions=_names(data["changed_functions"], "changed_functions"))


def instance_to_dict(instance: Instance) -> dict:
    return {
        "tests": [
            {
                "id": t.id,
                "runtime": t.runtime,
                "covered_functions": sorted(t.covered_functions),
            }
            for t in instance.tests
        ],
        "changed_functions": sorted(instance.changed_functions),
    }


def load_instance(path: str | Path) -> Instance:
    with open(path, "r", encoding="utf-8") as fh:
        return instance_from_dict(json.load(fh))


def save_instance(instance: Instance, path: str | Path) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(instance_to_dict(instance), fh, indent=2)
