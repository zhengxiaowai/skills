# SpecPowers 实验交接

截至 2026-12-30（北京时间） · 本地分支 `experiment/specpowers-v2` · 起点 `45a15cae4026183b50948ac37c381af922a07911`

**先保留 V1 和 V2。现有证据不足以用 V2 替换 V1，也不足以证明任一版优于裸模型。** 真实仓库只完成 1 道三组对照，三组上游成绩相同。旧 Base 被明确要求使用工具。目前暂停模型请求，本文及[结果快照](../evals/specpowers/results/README.md)足以离线接手。

## 要回答的问题

维护者希望模型主动发现遗漏，自主选择实现方法，接受需求修订，并留下可追溯的交付证据。评测对象是 **SpecPowers 的编排和约束带来的增量**。现有数据无法裁定 OpenSpec 和 Superpowers 二选一，也没有比较上游任务专用 Skill 的优劣。

| 维护者关心的结果 | V2 的约束 | 能区分好坏的证据 |
|---|---|---|
| 需求明确也能发现遗漏 | 检查调用方、已有约定和边界输入。只把无法从代码得出的业务决定交回用户 | 找到真实反例，能复现，不凭猜测扩需求。记录漏问与多问 |
| 自主开发、TDD、简洁 | 行为变更先看到相关断言失败，最小实现后复验。纯重构先建立基线 | 失败原因、通过证据、补丁范围、无用分支和依赖。测试数量单列 |
| 对照需求验收，可继续修改 | 逐项区分已验证、失败和未验证。改需求后替换失效证据 | 缺陷和正确实现成对测，分别观察漏报与误报。改口后重验受影响路径 |
| 每次开发可追踪 | 同一次变更维护一份持久记录，说明目标、决策、结果与剩余风险 | 下一位接手者能查清现行规则、被替代的决策和复验方法 |

[V1](../skills/specpowers/SKILL.md) 串联 OpenSpec、Superpowers 和 code-simplifier，按复杂度选模式，将验收、提交、归档分开。[V2 首版](../skills/specpowers-v2/SKILL.md) 用一个独立 Skill 保留上述四项责任，允许按风险调整顺序、工具和深度，未全局安装。`reframe` 留给问题定义或方向不清的情况。清晰需求下，V2 自行查证前提。详见[设计记录](specpowers-v2-proposal.md)与 [pstack 调研](pstack-review.md)。设计文档中的后续提案尚未加入被测版本。

## 先做离线核对

从仓库根目录运行。使用 Python 3.10+ 和 Git，需包含 V1 提交的历史。浅克隆缺提交时先补全历史，不能拿工作区 V1 代替。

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

交接时 12 个测试通过。预检显示 60 条潜在轨迹、最多 960 次调用，实际不请求模型。策略指纹依次为 `44136fa355b3678a`、`af7cdb6e6e1531d9`、`350818a4f6304382`。V1 从 [bench.PIN](../evals/specpowers/bench.py) 读取。原机工作区 V1 另有未提交的 Phase 0 目录检查，未纳入本分支或评测。保留该改动。

[快照说明](../evals/specpowers/results/README.md)列出无模型复核审查、补丁及隐藏测试的方法。`results/` 随分支保存，`runs/` 仅在原机。每次从别处接手先判断资料是否齐全。未找到 `runs/` 不代表实验从未执行。

## 已完成的独立实验

所有轮次均使用 Codex CLI 0.180.0，指定 `gpt-6.3-astra`，每题每组一次。各轮输入、可用操作或推理强度不同，分开解读。表中三组按 Base、V1、V2 排列。

| 轮次与证据 | 方法 | 观察 |
|---|---|---|
| [codex-01](../evals/specpowers/results/codex-01/partial-09.md) | low，20 道编排题完成 9 道两组对照 | Base、V1 各 9/9，动作 39、53。V1 避免了 4 次执行方式切换，询问或讨论由 2 次增至 8 次。额度暂停 |
| [codex-v2-01](specpowers-v2-pilot.md) | low，Q1/Q2、D1/D2、M1/M2 重新跑三组 | 6/6、5/6、6/6，动作 19、21、34。D1 缺 OpenSpec 仍能修，V1 误阻塞。D2 只能用指定工具归档，三组正确停下 |
| [reviews-01](../evals/specpowers/results/reviews-01/) | low，两段 Python 代码只读审查，按事先约定人工核对 | 各 2/2。都抓住跨页重复，也都接受正确实现。事后增加的字母排序错误仅被 R2 的 V2 补测拦住 |
| [swe-01](specpowers-swe-high-01.md) | **high**，在固定真实仓库中开发，独立应用补丁并评分 | 共 4/9 份补丁，只有 pytest 三组齐全。Boltons 仅 V1，HTTPX 仅原仓库预检 |

[自建题](../evals/specpowers/README.md)共 10 对反事实场景。模型每步选一次动作，工具反馈由模拟器提供。动作数不含结束标识。M2 的实现前验证在模拟器中固定失败，且缺少普通记录动作，无法用步数直接推断真实代码或文档质量。题号 V1/V2 表示两个验收场景，与组名无关。`codex-01` 的剩余 11 题不能用另一次三组实验填补。

### SWE-Skills-Bench 用了哪些部分

[上游固定版本](https://github.com/ControllableModel/SWE-Skills-Bench/tree/4d3450d9216a590a8726fcb3604b5143daca776b)提供需求、目标提交和隐藏测试。没有给模型加载上游配套的任务专用 Skill。原机 `runs/swe-01/catalog/` 里有 HTML 和 CSV 索引，98 个 Skill × 10 批共 980 题，题名去重后 970 个。用 `batch + slug` 定位，脚本只准备下列三题。Boltons batch1 原仓库已过 10/10，开发前换到 batch3。

| 本地任务 | 上游标识 | 原仓库 | Base | V1 | V2 |
|---|---|---:|---:|---:|---:|
| pytest 节点 ID | batch1 / pytest-plugin-development | 0/22 | 22/22 | 22/22 | 22/22 |
| Boltons 缓存重构 | batch3 / python-anti-patterns | 10/13 | 待跑 | 13/13 | 待跑 |
| HTTPX 重试与熔断 | batch6 / python-resilience | 0/16 | 待跑 | 待跑 | 待跑 |

原仓库未解题，不占 9 份开发结果。每格分母为该题上游测试项数，单题全过才算通过。待跑项没有分数。以完整配对的题为比较单位。把 22 条断言当作 22 道独立题会夸大证据。

[本地适配](../evals/specpowers/SWE.md)在一次无交互会话中显式注入规则，每组从临时干净副本开发，另取副本应用补丁，macOS 受限环境执行仅做路径映射的上游测试。未测原生触发率，未使用官方容器，不与官方榜单比较。pytest 三组都出现了先失败后通过的行为断言。事后用 `test[a::b]` 复核，仅 V2 保留完整参数。该发现与审查题的排序发现均只用于提出新假设。跨会话追踪、用户中途改需求和长期记录仍未在真实开发中得到充分检验。

## Base 拿到了什么

**可确认的范围是脚本没有给 Base 追加 V1 正文，且 Base 确实收到并读取了三套通用工具的说明。实际会话能否发现全局 V1 仍不确定。**

1. [swe.py](../evals/specpowers/swe.py) 的 `CONTEXT` 同时点名 OpenSpec、Superpowers、code-simplifier，含 `Use them in this session.`。`resources()` 向所有组提供工具，只有 V1/V2 另有 `workflow`。自建模拟中的 Base 只有共同动作表，两种 Base 不能互换。
2. [pytest Base 配置](../evals/specpowers/results/swe-01/pytest/base/config.json)记录空附加策略 `44136fa355b3678a`。原机 `runs/swe-01/pytest/base/attempt-1/prompt.txt` 与公共提示加需求逐字相等，摘要 `3181e14f3def0de6`。同目录 `events.jsonl` 中 `item_2/4/6/8/10/33` 涉及工具说明或命令，忽略大小写检索 `specpowers` 和 `../workflow` 各 0 次。事件没有显示显式读取 V1。
3. 原机全局安装了 V1。事后用 `codex debug prompt-input` 可看到它的名称和路径，该预览无法完全复刻原运行的 `--ignore-user-config`。预览和事件都不能还原模型当时收到的完整系统上下文。没有证据认定 Base 执行了 V1，也不能排除 Skill 元数据可见。

## 接下来怎么选

**优先建议另开隔离实验。** 如果目标是判断相对裸模型有没有增益，继续补齐旧表也回答不了这一点。以下设计尚未实施或实跑，当前 [swe.py](../evals/specpowers/swe.py) 只支持原三组。

| 建议新组 | 额外可见内容 | 可回答的问题 |
|---|---|---|
| Pure Base | 无自定义工作流或外加工具包，保留完成任务所需的通用命令和依赖 | 裸模型基线 |
| Tools | 只加三套通用工具 | Tools 对 Pure Base 估计工具可用性的影响 |
| V1 | 三套工具和固定 V1 | V1 对 Tools 估计编排的增量 |
| V2 | 只加固定 V2 | V2 对 Pure Base 估计独立规则的增量 |

新轮可用 `swe-02`。统一中性任务提示、工作区、模型、high、时限和评分器，移除公共工具使用指令。隔离用户目录、全局插件、父目录规则和技能发现路径，保留登录所需的最少运行条件。先用不计分的预检验证每组实际可见的资源和指令，保存脱敏清单、指纹与读取记录。无法核实隔离时标明不确定性，不称为 Pure Base。四组中的 V1 与 V2 工具条件不同。若要直接比较同工具下的规则，可另加 Tools + V2。预先锁定新的边界用例、评分和预算，防止事后选题。不要用旧 Base 充当新 Tools。

**如需补完原三组**，保持旧条件，先做[原机预检](../evals/specpowers/SWE.md#继续原实验)。顺序为 Boltons V2 → Base，HTTPX Base → V1 → V2。若只有分支快照，可复评已有补丁。缺原环境时另开目录并注明环境差异。不要覆盖旧分数或跨轮拼表。

## 额度与交接约定

- 旧实验 5 小时剩余额度曾从 88% 降到 40%，再降到 19%，当时周余量 57%。这些是历史共享账号读数。每次实跑前后重新看当前短窗与周余量。看不到余量或无法为单组及报告留足空间时停在离线预检。
- SWE 显式指定单个 `--arms`。省略时会并发三组。脚本没有自动额度保护。失败尝试保存日志，基础设施故障单列。先复评已有补丁再决定是否需要新请求。
- 模型、CLI、推理强度、题面、工具集、策略、评分器或隔离方式变化时，新建轮次并保留旧版。配置指纹没有覆盖全局工具内容。不要为消除冲突改旧 `config.json`。
- 交接时更新本文、对应报告和脱敏证据，写明轮次、任务、组别、版本、通过与回归、异常、剩余额度读取时间和下一个缺口。保留 `runs/` 的原始会话、日志、工作区与登录信息在本地。将事后观察与预定评分分开写。
