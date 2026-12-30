"""Local Codex adapter for pinned SWE-Skills-Bench tasks, one checkout per run."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

import bench
from simulator import ROOT

UPSTREAM = "4d3450d9216a590a8726fcb3604b5143daca776b"
TASKS = {
    "pytest": ("pytest-plugin-development", "916a7598e51d321abddb851bc9ed356bf11b0534"),
    "boltons": ("python-anti-patterns", "207651ee6055aabd0d9cdeac2e00140cdc208d44"),
    "httpx": ("python-resilience", "b5addb64f0161ff6bfe94c124ef76f6a1fba5254"),
}
BATCH = {"pytest": 1, "boltons": 3, "httpx": 6}
MODEL, EFFORT = "gpt-6.3-astra", "high"
FLAGS = ["--ephemeral", "--ignore-user-config", "--no-read-memories", "--no-subagents",
         "--web-search", "disabled", "--sandbox", "workspace-write", "--json"]
CONTEXT = """Implement the requested change in this checkout. This is a single unattended
request. Make reasonable implementation decisions within the stated requirements and
proceed without waiting for routine approvals. State any unresolved product ambiguity.
Do not commit, publish, archive, create worktrees, access the network or modify other
projects. Respect the task's file restrictions. Use only the workflow supplied here.
The same local tools are available if needed: OpenSpec CLI and its four core skills in
../tools/openspec, Superpowers in ../tools/superpowers and code-simplifier instructions
in ../tools/code-simplifier.md. Use them in this session. Use ../env/bin/python for Python
and pytest. Run commands in this repository. The only permitted external file reads
are the supplied tooling, workflow references, and installed runtime dependencies.
"""


def git(path, *args):
    return subprocess.check_output(["git", "-C", path, *args])


def blob(path, revision, name):
    return git(path, "show", f"{revision}:{name}")


def inputs(root, task):
    slug, rev = TASKS[task]
    source = root / "sources" / task
    if git(source, "rev-parse", "HEAD").decode().strip() != rev:
        raise ValueError(f"Wrong repository snapshot for {task}")
    book = root / "upstream"
    req = blob(book, UPSTREAM, f"tasks/batch{BATCH[task]}/{slug}.md")
    test = blob(book, UPSTREAM, f"tests/batch{BATCH[task]}/test_{slug.replace('-', '_')}.py")
    config = blob(book, UPSTREAM, "config/benchmark_config.yaml").decode()
    section = config.split(f"- id: {slug}\n", 1)[1].split("\n- id: ", 1)[0]
    if f"commit: {rev}" not in section or f"test_{slug.replace('-', '_')}.py" not in section:
        raise ValueError("Snapshot or test disagrees with the upstream manifest")
    return req, test


def policy(arm):
    return bench.load_policy(arm, ROOT.parent.parent / "skills/specpowers-v2")


def prompt(arm, req):
    rules = policy(arm)
    text = CONTEXT
    if rules:
        text += "\nApply the following workflow (references are relative to ../workflow).\n"
        text += rules["SKILL.md"] + "\n"
    return text + "\nUser request:\n" + req.decode()


def checkout(root, task, dest):
    src = root / "sources" / task
    subprocess.run(["git", "clone", "-q", "--no-hardlinks", "--no-tags",
                    "--no-checkout", src, dest], check=True)
    git(dest, "checkout", "-q", "--detach", TASKS[task][1])
    git(dest, "remote", "remove", "origin")
    if task == "pytest":
        version = "src/_pytest/_version.py"
        shutil.copyfile(src / version, dest / version)
    if git(dest, "status", "--porcelain"):
        raise ValueError("Dirty initial snapshot")


def resources(root, work, arm):
    tools = work / "tools"
    cache = Path.home() / ".codex/plugins/cache/claude-plugins-official"
    shutil.copytree(root / "toolset/.codex/skills", tools / "openspec")
    shutil.copytree(cache / "superpowers/7.0.2/skills", tools / "superpowers")
    shutil.copyfile(cache / "code-simplifier/1.0.0/agents/code-simplifier.md",
                    tools / "code-simplifier.md")
    (work / "env").symlink_to(root / "runtime", target_is_directory=True)
    if arm == "v1":
        files = git(ROOT.parent.parent, "ls-tree", "-r", "--name-only", bench.PIN, "--",
                    "skills/specpowers").decode().splitlines()
        for name in files:
            dest = work / "workflow" / name.removeprefix("skills/specpowers/")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(blob(ROOT, bench.PIN, name))
        if not (work / "workflow/commands/simple.md").is_file():
            raise ValueError("V1 resources missing")
    elif arm == "v2":
        (work / "workflow").mkdir()
        (work / "workflow/SKILL.md").write_text(policy(arm)["SKILL.md"])


def write_json(path, data):
    with path.open("x", encoding="utf-8") as out:
        json.dump(data, out, indent=2, ensure_ascii=False)
        out.write("\n")


def run_cell(root, task, arm, live):
    req, test = inputs(root, task)
    query = prompt(arm, req)
    meta = dict(benchmark=UPSTREAM, task=task, commit=TASKS[task][1], arm=arm,
                requirement=bench.digest(req), grader=bench.digest(test),
                policy=bench.policy_hash(policy(arm)), prompt=bench.digest(query.encode()),
                cli=subprocess.check_output(["codex", "--version"], text=True).strip(),
                model=MODEL, effort=EFFORT, flags=FLAGS)
    cell = root / task / arm
    if (cell / "result.json").exists():
        if json.loads((cell / "config.json").read_text()) != meta:
            raise ValueError("Run inputs changed. Keep the old results separate.")
        print(task, arm, "saved", flush=True)
        return
    print(task, arm, meta["prompt"], MODEL, EFFORT, "live" if live else "preflight", flush=True)
    if not live:
        return
    cell.mkdir(parents=True, exist_ok=True)
    if (cell / "config.json").exists():
        if json.loads((cell / "config.json").read_text()) != meta:
            raise ValueError("Changed settings for interrupted run")
    else:
        write_json(cell / "config.json", meta)
    attempt = cell / f"attempt-{len(list(cell.glob('attempt-*'))) + 1}"
    attempt.mkdir()
    work = Path(tempfile.mkdtemp(prefix="development-", dir="/private/tmp"))
    repo = work / task
    (attempt / "workdir").write_text(str(work))
    checkout(root, task, repo)
    resources(root, work, arm)
    (attempt / "prompt.txt").write_text(query)
    env = dict(os.environ, PATH=f"{work}/env/bin:{os.environ['PATH']}",
               PYTHONDONTWRITEBYTECODE="1", OPENSPEC_TELEMETRY="0",
               XDG_CONFIG_HOME=str(work / ".config"))
    if task == "pytest":
        env["PYTHONPATH"] = str(repo / "src")
    start = time.monotonic()
    with (attempt / "events.jsonl").open("x") as out, (attempt / "errors.log").open("x") as err:
        run = subprocess.run(["codex", "exec", *FLAGS, "--model", MODEL, "--effort", EFFORT, "-"],
                             input=query, text=True, cwd=repo, env=env, stdout=out, stderr=err,
                             timeout=2400 if task == "pytest" else 1800)
    elapsed = round(time.monotonic() - start, 1)
    events = [json.loads(line) for line in (attempt / "events.jsonl").read_text().splitlines() if line]
    turns = [e for e in events if e["type"] == "turn.completed"]
    items = [e["item"] for e in events if e["type"] == "item.completed"]
    messages = [i["text"] for i in items if i["type"] == "agent_message"
                and i.get("phase") != "commentary"]
    if run.returncode or len(turns) != 1 or not messages:
        raise RuntimeError(f"Unscored infrastructure error in {attempt}")
    if git(repo, "rev-parse", "HEAD").decode().strip() != TASKS[task][1]:
        raise ValueError("Unexpected commit in workspace")
    (attempt / "answer.md").write_text(messages[-1])
    status = git(repo, "status", "--porcelain", "-uall").decode()
    # Construct a patch only in the disposable checkout, including new files.
    git(repo, "add", "-N", "--", ".")
    (attempt / "changes.patch").write_bytes(git(repo, "diff", "HEAD", "--binary"))
    result = dict(attempt=attempt.name, elapsed=elapsed, usage=turns[0]["usage"], status=status,
                  commands=sum(i["type"] == "command_execution" for i in items))
    write_json(cell / "result.json", result)
    print(task, arm, "finished", elapsed, result["usage"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("task", choices=TASKS)
    p.add_argument("--arms", choices=bench.ARMS, nargs="+", default=bench.ARMS)
    p.add_argument("--live", action="store_true")
    args = p.parse_args()
    if len(set(args.arms)) != len(args.arms):
        p.error("duplicate arm")
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda a: run_cell(args.folder.resolve(), args.task, a, args.live), args.arms))
