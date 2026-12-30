"""Run the pinned upstream pytest suites after generation, on fresh macOS copies."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from xml.etree import ElementTree

import swe
from bench import ARMS, digest


def mapped_suite(original, task, repo):
    old = f'REPO_DIR = "/workspace/{task}"'.encode()
    if original.count(old) != 1:
        raise ValueError("Unexpected upstream path declaration")
    return original.replace(old, f'REPO_DIR = "{repo}"'.encode())


def isolated(root, temp, task, repo, args, timeout=330):
    # Boltons uses an ephemeral loopback listener in two existing socket tests.
    local = ('(allow network* (local ip "localhost:*") (remote ip "localhost:*"))'
             if task == "boltons" else "")
    runtime = temp / "runtime"
    if not runtime.exists():
        shutil.copytree(root / "runtime", runtime, symlinks=True)
    profile = f'''(version 1)(allow default)(deny network*){local}
        (deny file-read* (subpath "{Path.home()}"))
        (deny file-write*)
        (allow file-write* (subpath "{temp}") (literal "/dev/null"))'''
    env = dict(PATH=f"{runtime}/bin:/usr/bin:/bin", TMPDIR=str(temp), HOME=str(temp),
               SWE_REPO_DIR=str(repo), PYTHONDONTWRITEBYTECODE="1",
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", LANG="en_US.UTF-8")
    if task == "httpx":
        # The upstream test invokes pip install -e . in a subprocess. Keep its
        # interpreter, build dependencies and target confined to this copy.
        site, = runtime.glob("lib/python*/site-packages")
        if not (site / "pip").exists():
            shutil.copytree(root / "grade-packages/pip", site / "pip")
            shutil.copytree(root / "grade-wheels", temp / "wheels")
            pip = runtime / "bin/pip"
            pip.write_text(f'#!{runtime}/bin/python\nfrom pip._internal.cli.main import main\nraise SystemExit(main())\n')
            pip.chmod(0o755)
        env.update(PIP_NO_INDEX="1", PIP_FIND_LINKS=str(temp / "wheels"),
                   PIP_DISABLE_PIP_VERSION_CHECK="1", PIP_LOG=str(temp / "pip.log"))
    return subprocess.run(["/usr/bin/sandbox-exec", "-p", profile, runtime / "bin/python", *args],
                          cwd=repo, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          timeout=timeout, text=True)


def restore(root, task, arm, repo):
    swe.checkout(root, task, repo)
    if arm == "original":
        return b""
    cell = root / task / arm
    meta = json.loads((cell / "config.json").read_text())
    req, test = swe.inputs(root, task)
    if (meta["commit"] != swe.TASKS[task][1] or meta["grader"] != digest(test)
            or meta["prompt"] != digest(swe.prompt(arm, req).encode())
            or meta["model"] != swe.MODEL or meta["effort"] != swe.EFFORT):
        raise ValueError(f"Changed inputs for {cell}")
    result = json.loads((cell / "result.json").read_text())
    path = cell / result["attempt"] / "changes.patch"
    patch = path.read_bytes()
    if patch:
        swe.git(repo, "apply", "--whitespace=nowarn", str(path.resolve()))
    return patch


def grade(root, task, arm):
    _, original = swe.inputs(root, task)
    cell = root / task / arm
    cell.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="verification-") as folder:
        temp = Path(folder)
        repo = temp / task
        patch = restore(root, task, arm, repo)
        filename = temp / "test_hidden.py"
        filename.write_bytes(mapped_suite(original, task, repo))
        report = temp / "result.xml"
        proc = isolated(root, temp, task, repo, ["-m", "pytest", str(filename), "-v",
                        "--tb=short", "-rs", f"--junitxml={report}"])
        (cell / "grade.log").write_text(proc.stdout)
        if task == "httpx":
            log = (temp / "pip.log").read_text()
            (cell / "install.log").write_text(log)
            if "Successfully installed httpx" not in log:
                raise RuntimeError(f"Offline project install failed in {cell}")
        if proc.returncode not in (0, 1) or not report.exists():
            raise RuntimeError(f"Grader failed in {cell}: {proc.stdout[-800:]}")
        cases = ElementTree.parse(report).findall(".//testcase")
        names = [c.attrib["name"] for c in cases]
        expected = re.findall(r"^    def (test_\w+)\(", original.decode(), re.M)
        if sorted(names) != sorted(expected) or any(c.find("error") is not None
                or c.find("skipped") is not None for c in cases):
            raise RuntimeError(f"Unexpected test collection, error or skip in {cell}")
        failed = [c.attrib["name"] for c in cases if c.find("failure") is not None]
        if (not failed) != (proc.returncode == 0):
            raise RuntimeError("Exit status and report disagree")
        result = dict(task=task, arm=arm, patch=digest(patch), grader=digest(original),
                      passed=len(names) - len(failed), total=len(names), failed=failed)
        (cell / "score.json").write_text(json.dumps(result, indent=2) + "\n")
        print(task, arm, f"{result['passed']}/{result['total']}", failed[:3], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--tasks", choices=swe.TASKS, nargs="+", default=swe.TASKS)
    parser.add_argument("--arms", choices=["original", *ARMS], nargs="+", default=ARMS)
    opts = parser.parse_args()
    for task in opts.tasks:
        for arm in opts.arms:
            grade(opts.folder.resolve(), task, arm)
