# skills

## SpecPowers V2 评测交接

> 接手 Agent：先读本页及[详细交接文档](docs/specpowers-handoff.md)，再决定下一轮怎么做。当前实验已暂停，默认先离线复核，不直接发起新的模型请求。

### 1. 当前任务与结论

目标不是比较 OpenSpec 和 Superpowers 谁更好，而是判断 SpecPowers 的**编排规则是否给优秀模型带来增益，或反而限制其自主性**。维护者希望保留四项责任：主动澄清必要需求、自主实现与验证、对照需求验收并响应变更、留下可追踪的持久记录。

- 实验分支：`experiment/specpowers-v2`。
- 评估与交接代码：`42904e9`；完整会话归档：`2072fe3`。
- V1 固定基准：`45a15cae4026183b50948ac37c381af922a07911`；V2 首版为独立候选 Skill，未全局安装。
- **暂不替换 V1。** 已有样本太少，且旧 Base 并非明确隔离的裸模型，不能证明 V2 优于 V1，也不能证明两版相对裸模型的增益。

### 2. 已完成的实验（截至 2026-12-30）

| 轮次 | 范围 | 当前结果 |
|---|---|---|
| codex-01 | 自建编排题，Base/V1 | 9 道完整对照，两组均 9/9；剩余 11 道未跑 |
| codex-v2-01 | 自建 6 道题，三组 | Base 6/6、V1 5/6、V2 6/6 |
| reviews-01 | 2 道只读代码审查 | Base/V1/V2 均 2/2 |
| swe-01 | 3 个真实仓库，三组 | 仅完成 4/9 份开发补丁；pytest 三组齐全 |

SWE-Skills-Bench 当前断点：

| 任务 | 原仓库 | Base | V1 | V2 |
|---|---:|---:|---:|---:|
| pytest 节点 ID | 0/22 | 22/22 | 22/22 | 22/22 |
| Boltons 缓存重构 | 10/13 | 待跑 | 13/13 | 待跑 |
| HTTPX 重试与熔断 | 0/16 | 待跑 | 待跑 | 待跑 |

三种评测分别计分，不合并。单题的多个隐藏测试不视为独立任务，缺失结果不视为失败。

### 3. 首次接手：无模型开销的核对

从仓库根目录运行，需 Python 3.10+ 和完整 Git 历史。以下操作读取已提交的规则与快照；不启用 live 模式。

```sh
git branch --show-current
git status --short
git cat-file -e 45a15cae4026183b50948ac37c381af922a07911:skills/specpowers/SKILL.md

cd evals/specpowers
python3 -B -m unittest -q
python3 -B bench.py run --arms base v1 v2 --candidate ../../skills/specpowers-v2
python3 -B bench.py report results/codex-01/partial-09.jsonl
python3 -B bench.py report results/codex-v2-01/round.jsonl
```

此前干净副本验证 12 项测试通过。接手时以本次复核为准。`results/` 是可复核的提交快照；`runs/` 是本机工作目录，可能不在克隆中。不要覆盖历史结果，也不要用工作区未提交的 V1 改动替代固定基准。

### 4. 下一轮优先事项

**先解决 Base 隔离问题，再评估 V2 的真实增益。** 旧 SWE Base 未显式注入 V1 正文，但公共提示要求使用 OpenSpec、Superpowers 和 code-simplifier，并且实际读取了说明；全局 V1 元数据是否可见尚不确定。

建议新建轮次（如 `swe-02`），而不是改写旧成绩：

1. 先设计并离线验证 Pure Base（无自定义工作流）、Tools（只加三套通用工具）、V1（Tools + 固定 V1）、V2（固定独立 V2）。如需要同工具条件的直接对照，增加 Tools + V2。
2. 隔离用户目录、技能发现路径及插件，保存各组实际可见资源、策略指纹和隔离预检证据。无法核实的组不称为 Pure Base。
3. 固定中性任务提示、模型、high 推理强度、工作区、时限、评分器和预定题目；开始前核对额度，单组运行，留足报告用量。
4. 先用小规模配对验证，再根据结果决定是否扩样本或调整 V2；新旧轮次分开记录。

若维护者明确选择补齐旧三组表，按照[详细交接文档](docs/specpowers-handoff.md)及 [SWE 适配说明](evals/specpowers/SWE.md)的原条件与顺序续跑。此举不能解决裸模型基线问题。

### 5. 文件导航

| 文件 | 用途 |
|---|---|
| [docs/specpowers-handoff.md](docs/specpowers-handoff.md) | 完整交接：目标、方法、基线证据、断点、额度与下一步 |
| [docs/specpowers-evaluation-conversation.md](docs/specpowers-evaluation-conversation.md) | 完整可见对话记录（141 条），追溯用户原始需求与决策 |
| [skills/specpowers/SKILL.md](skills/specpowers/SKILL.md) · [skills/specpowers-v2/SKILL.md](skills/specpowers-v2/SKILL.md) | V1 与独立 V2 候选规则 |
| [V2 设计取舍](docs/specpowers-v2-proposal.md) · [pstack 调研](docs/pstack-review.md) | 设计来源及未实施提案 |
| [evals/specpowers/README.md](evals/specpowers/README.md) · [SWE 适配](evals/specpowers/SWE.md) | 自建模拟、只读审查、真实仓库评测的入口及运行方法 |
| [三组对照报告](docs/specpowers-v2-pilot.md) · [真实仓库报告](docs/specpowers-swe-high-01.md) | 历史证据、分数与限制 |
| [evals/specpowers/results/README.md](evals/specpowers/results/README.md) | 结果快照及离线复核方法 |

### 6. 接力要求

- 保留 V1 和 V2，不在证据不足时替换或全局安装 V2。原工作区遗留的 V1 Phase 0 改动不属于本轮。
- 默认不触发 live 模型请求；实跑前查当前额度，显式单组运行，额度不足或无法核实时暂停。
- 每轮记录模型、CLI、推理强度、输入、工具可见性、规则版本、测试、预算和实验结果。将预定评分与事后观察分开。
- 交接时更新详细文档及对应报告，保存可复核的脱敏结果快照，并记录下一项待办；原始会话、运行环境和凭据留在本机，不提交。
