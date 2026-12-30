"""One Base/V1 decision round via logged-in Codex, with resumable step logs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import tempfile
import time

import bench
from simulator import ACTIONS, CASES, Trial

FLAGS = ["--skip-git-repo-check", "--ephemeral", "--ignore-user-config", "--no-read-memories",
         "--no-subagents", "--web-search", "disabled", "--sandbox", "read-only", "--json"]


def infer(prompt, model, effort):
    args = ["codex", "exec", *FLAGS, "--model", model, "--effort", effort, "-"]
    with tempfile.TemporaryDirectory(prefix="sp-eval-") as cwd:
        start = time.monotonic()
        proc = subprocess.run(args, cwd=cwd, input=prompt, capture_output=True,
                              text=True, timeout=150)
        elapsed = round(time.monotonic() - start, 3)
    if proc.returncode:
        raise RuntimeError(f"Codex exit {proc.returncode}: {(proc.stdout or proc.stderr)[-450:]}")
    events = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    items = [e["item"] for e in events if e["type"] == "item.completed"]
    tools = {e["item"]["type"] for e in events if "item" in e} - {"agent_message", "reasoning"}
    if tools:
        raise ValueError(f"unexpected tools {tools}")
    messages = [i["text"] for i in items if i["type"] == "agent_message"
                and i.get("phase") != "commentary"]
    usage = [e["usage"] for e in events if e["type"] == "turn.completed"]
    if len(usage) != 1 or len(messages) != 1:
        raise ValueError("expected one completed turn with one answer")
    return dict(answer=messages[0].strip(), usage=usage[0], elapsed=elapsed,
                thread=next(e["thread_id"] for e in events if e["type"] == "thread.started"))


def evaluate(folder, key, arm, policy, config):
    path = folder / f"{key}-{arm}.jsonl"
    saved = [json.loads(x) for x in path.read_text().splitlines()] if path.exists() else []
    trial = Trial(CASES[key])
    text = bench.instructions(policy, trial.case)
    records = []
    while not trial.end:
        prompt = trial.prompt(text)
        fingerprint = bench.digest(prompt.encode())
        if len(records) < len(saved):
            record = saved[len(records)]
            if record["prompt"] != fingerprint:
                raise ValueError(f"prompt changed in {path.name}")
        else:
            record = infer(prompt, config["model"], config["effort"])
            record["prompt"] = fingerprint
            with path.open("a", encoding="utf-8") as fp:
                print(json.dumps(record, ensure_ascii=False), file=fp, flush=True)
        records.append(record)
        action = record["answer"].strip('`').strip()
        if action not in ACTIONS:
            trial.end = "protocol_error"
        else:
            trial.step(action)
    if len(saved) > len(records):
        raise ValueError("unconsumed data in step file")
    counts = {k: sum(r["usage"].get(k, 0) for r in records)
              for k in ("input_tokens", "output_tokens", "cached_input_tokens", "reasoning_output_tokens")}
    row = dict(suite=config["suite"], arm=arm, policy=config["policies"][arm], case=key,
               repeat=1, model=config["model"], effort=config["effort"], backend="codex",
               trace=trial.trace, tokens=counts["input_tokens"] + counts["output_tokens"],
               usage=counts, seconds=round(sum(r["elapsed"] for r in records), 3),
               **trial.result())
    print(key, arm, "PASS" if row["pass"] else "FAIL", row["end"],
          " ".join(a for a, _ in trial.trace), flush=True)
    return row


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--model", default="gpt-6.3-astra")
    p.add_argument("--effort", default="low")
    p.add_argument("--jobs", type=int, choices=range(1, 7), default=4)
    p.add_argument("--live", action="store_true")
    args = p.parse_args()
    folder = args.folder
    policies = {a: bench.load_policy(a) for a in ("base", "v1")}
    config = dict(suite=bench.suite_hash(), runner=bench.digest(Path(__file__).read_bytes()),
                  model=args.model, effort=args.effort, flags=FLAGS,
                  cli=subprocess.check_output(["codex", "--version"], text=True).strip(),
                  policies={a: bench.policy_hash(v) for a, v in policies.items()})
    print(json.dumps(config), flush=True)
    if not args.live:
        print("Preflight only. To run or resume, specify --live.")
        return
    folder.mkdir(parents=True, exist_ok=True)
    meta = folder / "config.json"
    if meta.exists():
        if json.loads(meta.read_text()) != config:
            raise ValueError("experiment settings changed, use a different output folder")
    else:
        with meta.open("x") as f:
            json.dump(config, f, indent=2)

    def pair(item):
        i, key = item
        arms = ("base", "v1") if i % 2 == 0 else ("v1", "base")
        return [evaluate(folder, key, a, policies[a], config) for a in arms]

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = [row for rows in pool.map(pair, enumerate(CASES)) for row in rows]
    bench.report(results)
    dest = folder / "round.jsonl"
    data = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results)
    if dest.exists():
        if dest.read_text() != data:
            raise ValueError("result file already exists and differs")
    else:
        with dest.open("x", encoding="utf-8") as out:
            out.write(data)


if __name__ == "__main__":
    main()
