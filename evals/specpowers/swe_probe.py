"""Post-hoc cross-checks. These numbers never enter the SWE-Skills-Bench score."""
import argparse
import json
from pathlib import Path
import tempfile

from bench import ARMS
from swe_grade import isolated, restore


def probe(root, task, arm):
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="probe-") as folder:
        temp = Path(folder)
        repo = temp / task
        restore(root, task, arm, repo)
        if task == "pytest":
            # See testing/test_main.py::test_parametrized_name_with_colons.
            check = """import sys, json
sys.path.insert(0, "src")
from _pytest._nodeid import split_nodeid
print(json.dumps(split_nodeid('src/pkg/test.py::test[a::b]')))
"""
            ret = isolated(root, temp, task, repo, ["-c", check])
            if ret.returncode:
                raise RuntimeError(ret.stdout[-500:])
            extra = json.loads(ret.stdout)
            target = "testing/test_nodeid_util.py"
            args = ["-c", "import sys;sys.path.insert(0,'src');import pytest;sys.exit(pytest.main(sys.argv[1:]))"]
        else:
            extra = None
            target = "tests/"
            args = ["-m", "pytest"]
        native = isolated(root, temp, task, repo, [*args, target, "-q", "-p", "no:cacheprovider", "--tb=short"])
        result = {"task": task, "arm": arm, "colon_case": extra, "exit": native.returncode,
                  "native": native.stdout.strip().splitlines()[-1]}
        cell = root / task / arm
        (cell / "native.log").write_text(native.stdout)
        (cell / "probe.json").write_text(json.dumps(result, indent=2) + "\n")
        print(result, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("task", choices=["pytest", "boltons"])
    p.add_argument("--arms", nargs="+", choices=ARMS, default=ARMS)
    args = p.parse_args()
    for arm in args.arms:
        probe(args.folder.resolve(), args.task, arm)
