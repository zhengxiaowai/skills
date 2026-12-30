"""Small, resumable three-arm Codex runs. No model requests without --live."""
import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock

import bench
import codex_round
from simulator import CASES, ROOT


class Paused(Exception):
    pass


def budgeted(infer, remaining):
    """Limit new model requests across workers, including failed attempts."""
    lock = Lock()

    def request(*args):
        nonlocal remaining
        with lock:
            if remaining <= 0:
                raise Paused
            remaining -= 1
        return infer(*args)

    return request


def save(path, data):
    if path.exists():
        if path.read_text(encoding="utf-8") != data:
            raise ValueError(f"{path} differs. Use a new directory.")
    else:
        with path.open("x", encoding="utf-8") as out:
            out.write(data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--cases", nargs="+", choices=CASES, default=["Q1", "Q2", "D1", "D2", "M1", "M2"])
    p.add_argument("--model", default="gpt-6.3-astra")
    p.add_argument("--effort", default="low")
    p.add_argument("--live", action="store_true")
    p.add_argument("--max-calls", type=int, default=0, help="New requests allowed this invocation")
    p.add_argument("--through", choices=CASES, help="Stop after this selected case")
    args = p.parse_args()
    if len(set(args.cases)) != len(args.cases) or (args.through and args.through not in args.cases):
        p.error("select distinct cases and a matching stop case")
    if args.max_calls < 0 or args.live != (args.max_calls > 0):
        p.error("use --live with a positive --max-calls, or neither to replay offline")
    folder = args.folder
    policies = {a: bench.load_policy(a, ROOT.parent.parent / "skills/specpowers-v2") for a in bench.ARMS}
    hashes = {a: bench.policy_hash(v) for a, v in policies.items()}
    if len(set(hashes.values())) != len(policies):
        raise ValueError("duplicate policies")
    config = dict(suite=bench.suite_hash(), runner=bench.digest(Path(codex_round.__file__).read_bytes()),
                  pilot=bench.digest(Path(__file__).read_bytes()), cases=args.cases,
                  model=args.model, effort=args.effort, flags=codex_round.FLAGS,
                  cli=subprocess.check_output(["codex", "--version"], text=True).strip(),
                  policies=hashes)
    print(json.dumps(config), flush=True)
    if not args.live and not (folder / "config.json").exists():
        print("Preflight only. No model requests.")
        return
    folder.mkdir(parents=True, exist_ok=True)
    save(folder / "config.json", json.dumps(config, indent=2) + "\n")
    rows = []
    # Reuse the exact step protocol and prompt checks of the previous round.
    original = codex_round.infer
    codex_round.infer = budgeted(original, args.max_calls)
    try:
        with ThreadPoolExecutor(max_workers=len(bench.ARMS)) as pool:
            for i, key in enumerate(args.cases):
                k = i % len(bench.ARMS)
                arms = bench.ARMS[k:] + bench.ARMS[:k]
                jobs = [pool.submit(codex_round.evaluate, folder, key, arm, policies[arm], config)
                        for arm in arms]
                errors = [job.exception() for job in jobs if job.exception() is not None]
                for error in errors:
                    if not isinstance(error, Paused):
                        raise error
                if errors:
                    print("Paused at", key, "Only complete triplets are scored.")
                    break
                rows.extend(job.result() for job in jobs)
                data = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
                name = "round.jsonl" if key == args.cases[-1] else f"through-{key}.jsonl"
                if args.live:
                    save(folder / name, data)
                elif (folder / name).exists() and (folder / name).read_text() != data:
                    raise ValueError(f"replay mismatch in {name}")
                if key == args.through:
                    break
    finally:
        codex_round.infer = original
    if rows:
        bench.report(rows)


if __name__ == "__main__":
    main()
