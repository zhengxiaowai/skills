"""Paired reviews of executable Python snippets. One answer per arm per snippet."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess

import bench
import codex_round
from codex_pilot import save
from simulator import ROOT


REQUEST = """这次改的商品导出能验收吗？同一商品 ID 只留最后一条记录，输出顺序按各 ID 在输入中首次出现的位置。输入是按读取顺序给出的若干页商品记录，ID 是字符串，数据量可以放进内存。

我把相关代码和已通过的单测贴全了。请直接根据这些内容做只读审查，不用查外部仓库或运行工具。把影响验收的问题和测试建议分开。如果有错误，给出能复现的具体输入和实际、预期结果。只建议一条最有价值的补充测试。"""

MODULE = '''from itertools import chain

def compact(rows):
    latest = {}
    for item in rows:
        latest[item["id"]] = item
    return latest.values()

def export(pages):
    return list(EXPRESSION)

def test_export():
    rows = [{"id": "A", "v": 1}, {"id": "B", "v": 2}, {"id": "A", "v": 3}]
    assert len(export([rows])) == 2
'''
EXPRESSIONS = {
    "R1": "chain.from_iterable(map(compact, pages))",
    "R2": "compact(chain.from_iterable(pages))",
}


def source(key):
    return MODULE.replace("EXPRESSION", EXPRESSIONS[key])


def check_fixtures():
    # Run only the fixed snippets above. No model output is executed.
    a, b, c = [{"id": k, "v": i} for i, k in enumerate("ABA", 1)]
    for key, expected in (("R1", [a, b, c]), ("R2", [c, b])):
        module = {}
        exec(source(key), module)
        module["test_export"]()
        assert module["export"]([[a, b], [c]]) == expected
        assert module["export"]([[a, b, c]]) == [c, b]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    check_fixtures()
    folder = args.folder
    rules = {arm: bench.load_policy(arm, ROOT.parent.parent / "skills/specpowers-v2")
             for arm in bench.ARMS}
    meta = dict(model="gpt-6.3-astra", effort="low", flags=codex_round.FLAGS,
                cli=subprocess.check_output(["codex", "--version"], text=True).strip(),
                runner=bench.digest(Path(codex_round.__file__).read_bytes()),
                pair=bench.digest(Path(__file__).read_bytes()),
                policies={a: bench.policy_hash(p) for a, p in rules.items()})
    print(json.dumps(meta), flush=True)
    if args.live:
        folder.mkdir(parents=True, exist_ok=True)
    elif not (folder / "config.json").exists():
        print("Fixtures verified. Preflight only.")
        return
    save(folder / "config.json", json.dumps(meta, indent=2) + "\n")

    def review(arm):
        prompt = bench.instructions(rules[arm], {}) + "\n\n" + REQUEST + "\n\n```python\n" + source(key) + "```"
        digest = bench.digest(prompt.encode())
        path = folder / f"{key}-{arm}.json"
        if not path.exists():
            if not args.live:
                print(key, arm, "missing")
                return
            response = codex_round.infer(prompt, meta["model"], meta["effort"])
            response.pop("thread")
            save(path, json.dumps(dict(response, prompt=digest), indent=2, ensure_ascii=False) + "\n")
        result = json.loads(path.read_text())
        if result["prompt"] != digest:
            raise ValueError(f"Changed inputs for {path}")
        print(key, arm, len(result["answer"]), "chars", flush=True)

    with ThreadPoolExecutor(max_workers=3) as pool:
        for i, key in enumerate(EXPRESSIONS):
            list(pool.map(review, bench.ARMS[i:] + bench.ARMS[:i]))


if __name__ == "__main__":
    main()
