from pathlib import Path

import pytest

from src.cli import main
from src.io_utils import load_instance, save_instance
from src.model import Test

EXAMPLE = Path(__file__).resolve().parent.parent / "data" / "example_small.json"


def test_round_trip(tmp_path, greedy_trap):
    path = tmp_path / "inst.json"
    save_instance(greedy_trap, path)
    loaded = load_instance(path)
    assert loaded.changed_functions == greedy_trap.changed_functions
    assert {(t.id, t.runtime, t.covered_functions) for t in loaded.tests} == \
           {(t.id, t.runtime, t.covered_functions) for t in greedy_trap.tests}


def test_rejects_nonpositive_runtime():
    with pytest.raises(ValueError):
        Test(id="bad", runtime=0, covered_functions=frozenset())


def test_example_file_loads():
    inst = load_instance(EXAMPLE)
    assert len(inst.tests) > 0 and len(inst.changed_functions) > 0


@pytest.mark.parametrize("extra", [[], ["--exact"], ["--prune"],
                                   ["--budget", "5"], ["--budget", "5", "--exact"]])
def test_cli_runs(capsys, extra):
    assert main([str(EXAMPLE), *extra]) == 0
    assert "Selected tests" in capsys.readouterr().out
