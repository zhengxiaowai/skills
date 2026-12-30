# 已保存的实验结果

[交接入口](../../../docs/specpowers-handoff.md) · [模拟与审查](../README.md) · [真实开发](../SWE.md)

本目录只存复核所需的快照。命令均从 `evals/specpowers` 运行，不请求模型。不要把 `results/` 用作工作目录或传给带 `--live` 的命令。

| 目录 | 含义 | 离线能复核什么 |
|---|---|---|
| [codex-01](codex-01/partial-09.md) | 9 道双组题，18 条轨迹 | 原始动作、模拟反馈和评分 |
| [codex-v2-01](codex-v2-01/round.jsonl) | 6 道三组题，18 条轨迹 | 独立于上一轮的三组对照 |
| [reviews-01](reviews-01/) | 6 份只读审查应答，已去除会话编号 | 原文、输入摘要、用量及事后错误变体 |
| [swe-01](swe-01/) | 3 个原仓库得分和 4 个完成的开发单元 | 固定提交、输入指纹、补丁、用量、评分和补充复核 |

`runs/` 在 Git 忽略范围内。逐步会话、私有路径、完整事件、目标仓库、隐藏测试、依赖和工具缓存都不随分支分发。新工作区不能只靠这份快照恢复中途对话。保留了所涉项目的 [pytest 许可](swe-01/pytest/LICENSE)和 [Boltons 许可](swe-01/boltons/LICENSE)。

## 复核编排和审查

```sh
python3 -B bench.py report results/codex-01/partial-09.jsonl
python3 -B bench.py report results/codex-v2-01/round.jsonl
```

两条命令分别重放操作和模拟反馈，核对结局与分组完整性。预期为 9/9、9/9 及 6/6、5/6、6/6。审查按[原量表](../README.md#单独检查代码审查能力)人工判分。若有原版 CLI 和完整 Git 历史，可执行 `python3 -B review_pair.py results/reviews-01` 核对夹具和输入指纹。

以下命令从归档的六份回答中提取补测字面量，使用原[复核逻辑](../review_mutations.py)，不执行模型生成的代码，也不依赖原机的 `runs/`。`True` 表示可以识别对应错误。

```sh
python3 -B - <<'PY'
from pathlib import Path
import json, review_mutations as review

for path in sorted(Path("results/reviews-01").glob("R*.json")):
    answer = json.loads(path.read_text())["answer"]
    print(path.stem, review.check(*review.literals(answer)))
PY
```

## 复核真实仓库

每份 `config.json` 记录模型、强度、CLI、提交、策略、需求、评分器和提示指纹。`result.json` 指向有效的 `attempt-*/changes.patch` 并记录改动文件、时间和用量。`score.json` 记录补丁和评分器指纹、通过数及失败项。`probe.json` 是补充观察，不参与主评分。原仓库仅有 `original/score.json`。

有 Python 即可核对分数与补丁的对应关系。此步不执行补丁。

```sh
python3 -B - <<'PY'
from pathlib import Path
import json, bench

scores = sorted(Path("results/swe-01").glob("*/*/score.json"))
assert len(scores) == 7
for path in scores:
    score = json.loads(path.read_text())
    cell = path.parent
    patch = b""
    if cell.name != "original":
        config = json.loads((cell / "config.json").read_text())
        result = json.loads((cell / "result.json").read_text())
        patch = (cell / result["attempt"] / "changes.patch").read_bytes()
        assert score["grader"] == config["grader"]
    assert score["patch"] == bench.digest(patch)
    assert score["passed"] + len(score["failed"]) == score["total"]
    print(score["task"], score["arm"], score["passed"], "/", score["total"])
PY
```

完整复评需要 macOS 的 `sandbox-exec`、原始输入与运行依赖，以及本分支包含 V1 历史的代码。原机可直接使用 `runs/swe-01`。新环境先按[准备说明](../SWE.md#新目录准备)构建 `runs/swe-new`，再把下面的 `inputs` 改成该路径。准备需联网，复评本身只用已下载的输入。先审阅补丁。以下命令在临时副本执行测试，不写回历史结果。

```sh
python3 -B - <<'PY'
from pathlib import Path
import json, shutil, tempfile
import swe_grade, swe_probe

saved = Path("results/swe-01")
inputs = Path("runs/swe-01").resolve()
with tempfile.TemporaryDirectory(dir="/private/tmp") as temp:
    root = Path(temp) / "check"
    shutil.copytree(saved, root)
    for name in ("sources", "upstream", "runtime", "grade-packages", "grade-wheels"):
        (root / name).symlink_to(inputs / name, target_is_directory=True)
    for score in sorted(saved.glob("*/*/score.json")):
        task, arm = score.parent.parts[-2:]
        swe_grade.grade(root, task, arm)
        actual = root / task / arm
        assert json.loads((actual / "score.json").read_text()) == json.loads(score.read_text())
        if (score.parent / "probe.json").exists():
            swe_probe.probe(root, task, arm)
            probes = [json.loads((p / "probe.json").read_text()) for p in (score.parent, actual)]
            for probe in probes:
                probe["native"] = probe["native"].split(" in ")[0]
            assert probes[0] == probes[1]
PY
```

交接时用原机已准备好的依赖复评，7 份评分与 4 份补充结果一致，比较时忽略测试耗时。原始逐步命令和红绿顺序只能从原机事件核对。快照本身不足以证明当时完整的系统提示或全局 Skill 清单。
