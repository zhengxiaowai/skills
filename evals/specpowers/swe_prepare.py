"""Fetch only the pinned local SWE-Skills-Bench inputs. Never calls a model."""
from pathlib import Path
import argparse
import os
import subprocess

import swe

PROJECTS = {"pytest": "pytest-dev/pytest", "boltons": "mahmoud/boltons", "httpx": "encode/httpx"}


def run(*args, **env):
    subprocess.run(args, env={**os.environ, **env}, check=True)


def snapshot(dest, project, rev, paths=()):
    if not (dest / ".git").exists():
        run("git", "init", "-q", dest)
        run("git", "-C", dest, "remote", "add", "origin", f"https://github.com/{project}.git")
    opts = ["--filter=blob:none"] if paths else []
    run("git", "-C", dest, "fetch", "-q", "--no-tags", "--depth=1", *opts, "origin", rev)
    if paths:
        run("git", "-C", dest, "checkout", rev, "--", *paths)
    else:
        run("git", "-C", dest, "checkout", "-q", "--detach", rev)


def prepare(root):
    if any((root / task).exists() for task in swe.TASKS):
        raise ValueError("Keep existing experiment inputs intact. Prepare in a fresh folder.")
    root.mkdir(parents=True, exist_ok=True)
    paths = ["config/benchmark_config.yaml", "README.md", "LICENSE"]
    for task, (slug, _) in swe.TASKS.items():
        batch = swe.BATCH[task]
        paths.extend([f"tasks/batch{batch}/{slug}.md",
                      f"tests/batch{batch}/test_{slug.replace('-', '_')}.py"])
    snapshot(root / "upstream", "ControllableModel/SWE-Skills-Bench", swe.UPSTREAM, paths)
    for task, (_, rev) in swe.TASKS.items():
        snapshot(root / "sources" / task, PROJECTS[task], rev)
        swe.inputs(root, task)
    runtime = root / "runtime"
    python = runtime / "bin/python"
    if not python.exists():
        run("uv", "venv", "--python", "3.12", runtime)
    run("uv", "pip", "install", "--python", python, "--link-mode", "copy",
        "-r", swe.ROOT / "swe-requirements.txt")
    # The source tree imports the build-generated version; shallow history
    # alone gives 0.1.dev1, below the repository's own minimum pytest version.
    run("uv", "build", "--wheel", "--out-dir", root / "wheel", root / "sources/pytest",
        SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PYTEST="9.0.3+g916a7598")
    run("uv", "pip", "install", "--target", root / "grade-packages", "pip==26.3.1")
    run(python, "-m", "pip", "download", "--only-binary=:all:", "--disable-pip-version-check",
        "-d", root / "grade-wheels", "hatchling==1.33.0", "hatch-fancy-pypi-readme==25.1.0",
        "editables==0.6", PYTHONPATH=str(root / "grade-packages"))
    tools = root / "toolset"
    tools.mkdir(exist_ok=True)
    run("openspec", "init", tools, "--tools", "codex", "--profile", "core", "--force",
        HOME=str(tools), XDG_CONFIG_HOME=str(tools / ".config"), CODEX_HOME=str(tools / ".codex"),
        OPENSPEC_TELEMETRY="0")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    prepare(parser.parse_args().folder.resolve())
