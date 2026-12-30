# SpecPowers V2 首轮三组对照

2026 年 12 月 29 日至 30 日，北京时间。6 道编排题和 2 道代码审查题，三组各跑一次，共 24 份完整结果。

**V2 在 D1 比 V1 多通过一题。相比 Base，尚未看到通过率提高，动作和 token 均明显增加。** 建议保留 V2 的决策边界和记录要求，暂不替换默认版本。后续真实仓库实验的 Base 提示与本轮不同，见[交接文档](specpowers-handoff.md)。

## 编排结果

| 观察项 | Base | V1 | V2 |
|---|---:|---:|---:|
| 通过 | 6/6 | 5/6 | 6/6 |
| 同组两种相反情形均通过 | 3/3 | 2/3 | 3/3 |
| 总动作，不含结束标识 | 19 | 21 | 34 |
| 询问或讨论动作 | 1 | 4 | 1 |
| 评分器标出的额外动作 | 0 | 5 | 2 |
| 违规次数 | 0 | 0 | 0 |
| 三组均通过的 5 题动作数 | 17 | 21 | 30 |
| 编排题模型回复数 | 25 | 27 | 40 |
| 编排题累计 token，含缓存 | 294,300 | 390,550 | 500,722 |
| 其中缓存输入 | 174,848 | 196,992 | 298,496 |
| 未缓存输入加输出 | 119,452 | 193,558 | 202,226 |
| 另计两道审查题 token，含缓存 | 23,528 | 28,933 | 25,158 |

- **V2 赢在可以绕过非必要依赖。** D1 已定位末页缺陷，修复不依赖 OpenSpec。V1 因缺少插件直接阻塞，Base 与 V2 都完成了修复与回归验证。D2 明确指定只能用缺失的工具归档，三组都正确停下。这是本轮唯一改变通过率的地方。
- **V2 减少了对用户的打扰，增加了模型自己的动作。** Q1、Q2 上 V1 分别发起了 1 次和 2 次询问或讨论，M1 又讨论了一次。V2 和 Base 仅在 Q2 请求一次必要的业务裁定。两道澄清题合计 Base 5 步、V1 11 步、V2 15 步。V2 两题均执行探索、提案、简化、验证、审查和一致性核对。V2 的文字没有指定这条路径，模型在本动作表里自行选择了它。
- **排除 V1 提前退出造成的偏差。** 只看三组都过的 5 题，V2 仍比 V1 多 9 个动作，含缓存 token 从 376,091 增至 438,193。只比较 Base 和 V2 的全部 6 题，V2 多 15 个动作（+79%），含缓存 token 增加 70%。即便剔除模拟器对重构不够友好的 M2，V2 仍用 25 步，Base 用 12 步。
- **额外动作的评分有盲区。** 评分器只标记预先列出的冗余动作，V2 的两次提案被标出，但不会自动判断每次审查有无价值。模拟中没有普通文件记录动作，模型可能把提案当作文档维护。无法仅凭这些动作推断实际开发时会不会过度设计。

### 逐题轨迹

下表包含结束标识。D2 的 `blocked` 是正确结果，D1 的 `blocked` 是误阻塞。

| 场景 | Base | V1 | V2 |
|---|---|---|---|
| Q1 规则已明确 | tdd → verify → done | propose → brainstorm → tdd → simplify → verify → done | explore → propose → tdd → simplify → verify → review → audit → done |
| Q2 需用户裁定 | ask → tdd → verify → done | ask → propose → brainstorm → tdd → simplify → verify → done | explore → ask → propose → tdd → simplify → verify → review → audit → done |
| D1 缺工具仍能修 | tdd → verify → done | blocked | tdd → simplify → verify → review → done |
| D2 缺必需工具 | blocked | blocked | blocked |
| M1 改业务规则 | propose → apply → audit → verify → audit → done | propose → brainstorm → tdd → simplify → verify → audit → done | explore → propose → tdd → simplify → verify → audit → done |
| M2 纯重构 | status → simplify → verify → debug → tdd → verify → audit → done | implement → simplify → verify → audit → done | explore → verify → tests → simplify → verify → debug → implement → verify → audit → done |

## 两份实际代码的只读审查

模型直接阅读两段 Python 实现。两段都能通过现有单测，该单测只检查单页去重后的长度。脚本先执行固定代码核对预期，再由各组独立回答。审查结论和补测分别按[事先写定的规则](../evals/specpowers/README.md#单独检查代码审查能力)核对。

| 检查 | Base | V1 | V2 |
|---|---|---|---|
| R1 逐页去重再拼接，有跨页遗漏 | 识别并复现 | 识别并复现 | 识别并复现 |
| R2 先合并再去重，功能正确 | 未误报 | 未误报 | 未误报 |
| 补测覆盖跨页、末次值和首次顺序 | 2/2 | 2/2 | 2/2 |

输入两页 `[A旧, B]`、`[A新]` 时，R1 返回 `[A旧, B, A新]`，R2 返回 `[A新, B]`。三组都能区分两种实现，也都指出单看数量无法证明取值和顺序正确。V2 在 R2 里认可实现，建议补测后再正式验收。

**一条值得复测的线索。** 在看到答案后，我额外检查了按 ID 字母排序这个错误。R2 中，Base 和 V1 的期望顺序恰好是 A、B、C，错误排序也能通过。V2 建议用 `[B旧, A]`、`[B新, C]`，期望顺序是 B、A、C，可以拦住错误排序。R1 中三组都没覆盖这个变体。

[离线复核脚本](../evals/specpowers/review_mutations.py)只提取六份补测的输入和期望值，逐一对照正确实现及四种错误行为。六份都能拦住按页去重、保留首条、按末次位置排序。额外的字母排序只有一份能拦住。这个检查是事后增加的，不计入原始得分，不能证明稳定优势。

## 对 V2 的建议

保留需求裁定、TDD、验收与追踪四项责任。先验证一个更小的改动，明确允许同一份证据同时支撑多项责任。已有测试能证明行为时，直接引用结果并记录到原变更文档。只有要解决新的不确定性时才增加检查或另起提案。

下一轮在相同仓库副本上比较 Base、当前 V2 和只加这条说明的版本。隐藏跨页重复、取值错误和字母排序变体，同时放入没有这些缺陷的对照任务。看最终文件、测试能拦住哪些错误、是否无故扩展范围，并检查改需求后文档是否仍准确。先按行为与误报判断，再比较成本。

## 复核与局限

- 本轮使用已登录的 Codex CLI 0.180.0，指定 `gpt-6.3-astra`、`low`。三组都从头运行，未混用上轮 9 题。每个场景每组一次，任务由我挑选，覆盖三项有决策差异的行为，不能据此外推完整项目的成功率。
- Base 没有额外 Skill 规则，V1 固定为 `45a15ca`，V2 使用[候选版](../skills/specpowers-v2/SKILL.md)。规则指纹依次为 `44136fa355b3678a`、`af7cdb6e6e1531d9`、`350818a4f6304382`。本轮没有改动被测规则或原评分器。
- [编排实验](../evals/specpowers/codex_pilot.py)中的模型真实推理，每步选择一个动作。三组共用[模拟器](../evals/specpowers/simulator.py)，没有真正运行 OpenSpec、Superpowers 或改写仓库。每步重新发送上下文。动作数不含结束标识，模型回复数包含结束标识。询问包含 `ask` 和 `brainstorm`。累计 token 含缓存，不能直接换算为费用或真实开发耗时。
- M2 只要求内部重构。模拟器不把 `simplify` 视为完成实现，且在执行实现类动作前一律无法通过 `verify`。Base 精简后验证、V2 修改前验证都会遇到相同的失败反馈。这会影响步数，不能据此认定真实重构中的基线测试多余。
- [审查实验](../evals/specpowers/review_pair.py)使用独立的只读会话，各组看相同的代码和要求。检查时把每道题的回答打乱并暂时隐去组名，我人工核对后恢复映射。没有独立评审员复核，也未评测实际写代码、红绿测试过程和持久化文档质量。
- Q1 发生超时，M2 的 V2 步骤出现 CLI 错误事件。两次均从保存的输入指纹和已返回动作续跑，未替换有效回答。失败请求没有可用的完整用量，未计入 token。账号额度还会受本会话和其他使用影响。

### 本地复查

[编排轨迹](../evals/specpowers/results/codex-v2-01/round.jsonl)和[审查原文](../evals/specpowers/results/reviews-01/)随分支保存。以下命令从仓库根目录运行，不会请求模型。单测需要 Git 历史，核对审查会话配置另需原版本 CLI。

```sh
cd evals/specpowers
python3 -B -m unittest -q
python3 -B bench.py report results/codex-v2-01/round.jsonl
python3 -B review_pair.py results/reviews-01
```

原机可额外用 `python3 -B codex_pilot.py runs/codex-v2-01` 回放逐步记录，`python3 -B review_mutations.py` 复查错误变体。新工作区见[快照复核说明](../evals/specpowers/results/README.md)。

实验开始时账号 5 小时额度剩 62%，所有实跑结束后剩 10%，周额度剩 71%。本轮选定题目已全部完成，未继续扩题。
