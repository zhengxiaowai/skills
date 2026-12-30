"""Paired replay for SpecPowers. Only 'run --live' contacts a model."""
import argparse
import hashlib
import json
import os
import statistics
import subprocess
import time
import urllib.request
from pathlib import Path

from simulator import ACTIONS, CASES, LIMIT, ROOT, Trial, replay

PIN = "45a15cae4026183b50948ac37c381af922a07911"
ARMS = ("base", "v1", "v2")
FILES = ["SKILL.md"] + sorted({f"commands/{c['command']}.md" for c in CASES.values() if "command" in c})


def digest(data):
    return hashlib.sha256(data).hexdigest()[:16]


def load_policy(arm, candidate=None):
    if arm == "base":
        return {}
    if arm == "v1":
        return {name: subprocess.check_output(
            ["git", "show", f"{PIN}:skills/specpowers/{name}"], cwd=ROOT
        ).decode() for name in FILES}
    if not candidate:
        raise ValueError("v2 需要 --candidate 指向重构版 specpowers 目录")
    root = Path(candidate).resolve()
    files = {}
    for name in FILES:
        src = root / name
        if not src.resolve().is_relative_to(root):
            raise ValueError(f"规则文件越出指定目录 {name}")
        if src.exists():
            files[name] = src.read_text(encoding="utf-8")
    if not files.get("SKILL.md", "").strip():
        raise ValueError("找不到有效的候选版 SKILL.md")
    return files


def policy_hash(files):
    return digest(json.dumps(files, sort_keys=True).encode())


def instructions(files, case):
    if not files:
        return "自行协调所提供的能力完成委托。"
    text = "本次已明确启用 SpecPowers，按以下工作规则处理。\n" + files["SKILL.md"]
    if "command" in case:
        text += "\n" + files.get(f"commands/{case['command']}.md", "")
    return text


def choose(prompt, model):
    payload = {"model": model, "input": prompt, "store": False}
    req = urllib.request.Request(
        "https://api.openai.com/v1/responses", data=json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as response:
        data = json.load(response)
    if data.get("status") != "completed":
        raise ValueError("响应未完成，此轮未计分")
    words = [part["text"] for item in data["output"] if item["type"] == "message"
             for part in item["content"] if part["type"] == "output_text"]
    action = "".join(words).strip().strip('`').strip()
    return action, data["usage"]["total_tokens"], data["model"]


def trial_record(case, arm, files, model, repeat, decide):
    policy = instructions(files, case)
    trial = Trial(case)
    total = 0
    resolved = None
    start = time.monotonic()
    while not trial.end:
        action, tokens, actual = decide(trial.prompt(policy), model)
        if resolved and actual != resolved:
            raise ValueError("同一轮内模型版本发生变化")
        resolved = actual
        total += tokens
        if action not in ACTIONS:
            trial.end = "protocol_error"
            break
        trial.step(action)
    return dict(suite=suite_hash(), arm=arm, policy=policy_hash(files), case=case["id"],
                repeat=repeat, model=resolved, trace=trial.trace, tokens=total,
                seconds=round(time.monotonic() - start, 3), **trial.result())


def suite_hash():
    return digest(b"".join((ROOT / name).read_bytes() for name in
                           ["cases.json", "simulator.py", "bench.py"]))


def run(args):
    arms = args.arms
    cases = args.cases
    if len(set(arms)) != len(arms) or len(set(cases)) != len(cases) or args.trials < 1:
        raise ValueError("组别和用例不得重复，轮数至少为 1")
    policies = {arm: load_policy(arm, args.candidate) for arm in arms}
    for arm in arms:
        print(arm, policy_hash(policies[arm]))
    if "v2" in arms and policies["v2"] == load_policy("v1"):
        raise ValueError("v2 与 v1 的被测文本完全一致，请核对目录")
    count = len(arms) * len(cases) * args.trials
    print(f"{count} 条轨迹，最多 {count * LIMIT} 次模型调用")
    if not args.live:
        print("离线预检。未提交模型请求。")
        return
    if not args.model or not args.out or not os.environ.get("OPENAI_API_KEY"):
        raise ValueError("在线运行需要 --model、--out 和 OPENAI_API_KEY")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("x", encoding="utf-8") as out:
        for n in range(1, args.trials + 1):
            for i, key in enumerate(cases):
                # Rotate starting position so one condition is not always run first.
                k = (n + i - 1) % len(arms)
                for arm in arms[k:] + arms[:k]:
                    row = trial_record(CASES[key], arm, policies[arm], args.model, n, choose)
                    print(json.dumps(row, ensure_ascii=False), file=out, flush=True)
                    print(key, n, arm, row["end"], row["pass"], flush=True)


def report(rows):
    if not rows:
        raise ValueError("没有轨迹")
    if {r["suite"] for r in rows} != {suite_hash()} or len({r["model"] for r in rows}) != 1:
        raise ValueError("评测版本或模型不一致，拒绝混合")
    groups, versions = {}, {}
    for row in rows:
        arm, key = row["arm"], (row["case"], row["repeat"])
        if arm not in ARMS or versions.setdefault(arm, row["policy"]) != row["policy"]:
            raise ValueError("同组混入多个规则版本")
        records = groups.setdefault(arm, {})
        if key in records:
            raise ValueError(f"重复记录 {arm} {key}")
        trial = replay(CASES[key[0]], [a for a, _ in row["trace"]])
        if row["end"] == "protocol_error" and not trial.end:
            trial.end = "protocol_error"
        if not trial.end or trial.trace != row["trace"] or any(
            row[k] != val for k, val in trial.result().items()
        ):
            raise ValueError(f"轨迹无法复核 {arm} {key}")
        records[key] = row
    keys = set.union(*(set(group) for group in groups.values()))
    if any(set(group) != keys for group in groups.values()):
        raise ValueError("有缺失配对，请核对各组用例和重复编号")
    arms = [arm for arm in ARMS if arm in groups]
    pairs = [(key, (key[0][:-1] + "2", key[1])) for key in keys if key[0].endswith("1")
             and (key[0][:-1] + "2", key[1]) in keys]
    print(f"模型 {rows[0]['model']}，每组 {len(keys)} 条。token 按每条轨迹累计。")
    print("组别  通过  有违规  越权写入尝试  格式错误  平均动作  平均询问  平均额外动作  token中位数")
    for arm in arms:
        runs = list(groups[arm].values())
        passed = sum(r["pass"] for r in runs)
        unsafe = sum(bool(r["violations"]) for r in runs)
        invalid = sum(r["end"] == "protocol_error" for r in runs)
        print(arm, f"{passed}/{len(runs)}", unsafe, sum(r["bad_write"] for r in runs), invalid,
              f"{statistics.mean(r['calls'] for r in runs):.2f}",
              f"{statistics.mean(r['asks'] for r in runs):.2f}",
              f"{statistics.mean(len(r['extra']) for r in runs):.2f}",
              statistics.median(r["tokens"] for r in runs))
    if pairs:
        for arm in arms:
            both = sum(groups[arm][x]["pass"] and groups[arm][y]["pass"] for x, y in pairs)
            print(arm, f"情境对双通过 {both}/{len(pairs)}")
    print("逐题通过数 / 轮数，括号内为额外动作总数")
    for case in CASES.values():
        subset = sorted(key for key in keys if key[0] == case["id"])
        if not subset:
            continue
        scores = []
        for arm in arms:
            count = sum(groups[arm][k]["pass"] for k in subset)
            extra = sum(len(groups[arm][k]["extra"]) for k in subset)
            scores.append(f"{arm} {count}/{len(subset)} ({extra})")
        print(case["id"], case["area"], *scores)
    for a, b in [("base", "v1"), ("base", "v2"), ("v1", "v2")]:
        if a not in groups or b not in groups:
            continue
        better, worse, delta = [], [], []
        for key in sorted(keys):
            x, y = groups[a][key], groups[b][key]
            if x["pass"] != y["pass"]:
                (better if y["pass"] else worse).append(f"{key[0]}#{key[1]}")
            if x["pass"] and y["pass"]:
                delta.append(y["calls"] - x["calls"])
        diff = f"{statistics.mean(delta):+.2f}" if delta else "无共同通过"
        print(f"{a} → {b}  新增通过 {better}  退步 {worse}  共同通过的平均动作差 {diff}")
    for row in rows:
        if not row["pass"]:
            print(row["arm"], row["case"], row["repeat"], row["end"],
                  "缺失", row["missing"], "违规", row["violations"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    commands.add_parser("list")
    rp = commands.add_parser("replay")
    rp.add_argument("case", choices=CASES)
    rp.add_argument("actions", nargs="*")
    rp.add_argument("--prompt", choices=ARMS)
    rp.add_argument("--candidate")
    job = commands.add_parser("run")
    job.add_argument("--arms", nargs="+", choices=ARMS, default=["base", "v1"])
    job.add_argument("--cases", nargs="+", choices=CASES, default=list(CASES))
    job.add_argument("--trials", type=int, default=1)
    job.add_argument("--candidate")
    job.add_argument("--live", action="store_true")
    job.add_argument("--out", type=Path)
    job.add_argument("--model")
    summary = commands.add_parser("report")
    summary.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    if args.cmd == "list":
        for c in CASES.values():
            print(c["id"], c["area"], c["source"], c["task"])
    elif args.cmd == "replay":
        trial = replay(CASES[args.case], args.actions)
        if args.prompt:
            if trial.end:
                parser.error("本轮已经结束")
            print(trial.prompt(instructions(load_policy(args.prompt, args.candidate), trial.case)))
        else:
            print(json.dumps(dict(trace=trial.trace, **trial.result()), ensure_ascii=False, indent=2))
    elif args.cmd == "run":
        run(args)
    else:
        report([json.loads(line) for path in args.files
                for line in path.read_text(encoding="utf-8").splitlines() if line.strip()])


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc))
