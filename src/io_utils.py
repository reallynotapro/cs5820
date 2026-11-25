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


def instance_from_dict(data: dict) -> Instance:
    tests = [
        Test(
            id=str(t["id"]),
            runtime=float(t["runtime"]),
            covered_functions=frozenset(t.get("covered_functions", [])),
        )
        for t in data["tests"]
    ]
    return Instance(tests=tests, changed_functions=frozenset(data["changed_functions"]))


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
