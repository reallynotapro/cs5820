from pathlib import Path

import pytest

from src.cli import main
from src.generator import generate_instance
from src.io_utils import instance_from_dict, load_instance, save_instance
from src.model import Test

EXAMPLE = Path(__file__).resolve().parent.parent / "data" / "example_small.json"
TRAP = EXAMPLE.parent / "example_greedy_trap.json"


def test_round_trip(tmp_path, greedy_trap):
    path = tmp_path / "inst.json"
    save_instance(greedy_trap, path)
    loaded = load_instance(path)
    assert loaded.changed_functions == greedy_trap.changed_functions
    assert {(t.id, t.runtime, t.covered_functions) for t in loaded.tests} == \
           {(t.id, t.runtime, t.covered_functions) for t in greedy_trap.tests}


@pytest.mark.parametrize("runtime", [0, -1.0, float("nan"), float("inf")])
def test_rejects_bad_runtime(runtime):
    with pytest.raises(ValueError):
        Test(id="bad", runtime=runtime, covered_functions=frozenset())


@pytest.mark.parametrize("data", [
    {"tests": [{"id": "t", "runtime": 1}, {"id": "t", "runtime": 2}],
     "changed_functions": []},                                   # duplicate id
    {"tests": [{"id": "t", "runtime": 1, "covered_functions": "abc"}],
     "changed_functions": []},                                   # string, not list
    {"tests": [], "changed_functions": "abc"},                   # string, not list
])
def test_rejects_malformed_instance(data):
    with pytest.raises(ValueError):
        instance_from_dict(data)


def test_example_file_loads():
    inst = load_instance(EXAMPLE)
    assert len(inst.tests) > 0 and len(inst.changed_functions) > 0


@pytest.mark.parametrize("extra", [[], ["--exact"], ["--prune"],
                                   ["--budget", "5"], ["--budget", "5", "--exact"]])
def test_cli_runs(capsys, extra):
    assert main([str(EXAMPLE), *extra]) == 0
    assert "Selected tests" in capsys.readouterr().out


def test_trap_example_shows_greedy_above_opt(capsys):
    """The second demo file: greedy 3.0 vs OPT 2.1, ratio 1.429."""
    assert main([str(TRAP), "--exact"]) == 0
    out = capsys.readouterr().out
    assert "3.000" in out and "2.100" in out and "1.429" in out


@pytest.mark.parametrize("extra", [[], ["--exact"], ["--budget", "5"]])
def test_cli_handles_empty_suite(tmp_path, capsys, extra):
    path = tmp_path / "empty.json"
    path.write_text('{"tests": [], "changed_functions": ["f"]}')
    assert main([str(path), *extra]) == 0
    assert "Uncoverable changed functions: f" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [
    ["does_not_exist.json"],
    [str(EXAMPLE), "--budget", "-1"],
    [str(EXAMPLE), "--budget", "5", "--prune"],
])
def test_cli_rejects_bad_usage(argv):
    with pytest.raises(SystemExit) as exc:
        main(argv)
    assert exc.value.code == 2


def test_cli_refuses_exact_on_large_suite(tmp_path):
    path = tmp_path / "big.json"
    save_instance(generate_instance(n_tests=40, n_functions=50, n_changed=10, seed=0), path)
    with pytest.raises(SystemExit) as exc:
        main([str(path), "--exact"])
    assert exc.value.code == 2
