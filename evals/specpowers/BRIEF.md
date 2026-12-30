# 如何判断自己的 SpecPowers 值不值得保留

**主要问题是编排规则的增量价值。** 你把 OpenSpec 的规格工作交给 Superpowers 执行，再把结果带回原变更核对。评测要找出哪次交接避免了错误，哪条限制导致重复工作，以及删掉某条规则可能放走什么错误。

## 区分三个问题

| 解释 | 可观察的信号 | 本次处理 |
|---|---|---|
| 编排策略评测（orchestration policy evaluation） | 同一份规格已批准，一组直接接手，另一组重写计划或漏掉验收 | 主问题。根据 [SpecPowers 的职责划分](../../skills/specpowers/SKILL.md) 和用户说明，固定工具反馈，只换编排规则 |
| 端到端评测（end-to-end evaluation） | 相同仓库的隐藏测试通过率、真实耗时或人工介入次数改变 | 适合复核模拟差异。它同时受底层工具、环境和模型写代码能力影响 |
| 触发评测（trigger evaluation） | 自然请求下技能被漏载或误载 | 本轮强制载入规则，排除发现机制。另测时要有应触发和不应触发的请求，见 [Agent Skills 的触发评测](https://agentskills.io/skill-creation/optimizing-descriptions) |

只拿 Superpowers 做对照，会把新增 OpenSpec 的作用一并算入。在本轮中，三组都能使用同一套工具替身。base 不附加 SpecPowers，v1 和 v2 各加载一个版本。v2 对 v1 回答重构效果，两版分别对 base 回答额外规则是否有帮助。

## 决定设计的术语

按对本评测结论的影响排序。链接指向术语用法，右栏给出可直接使用的指令。

| 概念 | 在此处的含义 | 可交给执行者的指令 |
|---|---|---|
| 1. [对照基线 Baseline](https://agentskills.io/skill-creation/evaluating-skills) | 用其他条件相同的参照组衡量新增规则的影响。对应 base | 保留两套工具及其返回值，只拿掉 SpecPowers |
| 2. [配对比较 Paired comparison](https://www.itl.nist.gov/div898/handbook/eda/section3/eda353.htm) | 同一题、同一重复编号的两次观察一一对应。对应 report | 列出由通变败和由败变通的题号，缺配对时拒绝混算 |
| 3. [桩 Stub](https://martinfowler.com/bliki/TestDouble.html) | 用预设答复替代真实调用，固定底层能力。对应 V1、V2 的 verify | 同一条件下总返回相同故障，修复后再返回新结果 |
| 4. [路由 Routing](https://www.anthropic.com/research/building-effective-agents) | 依据输入把工作交给合适的处理方式。对应 C1、C2、M1、M2 | 依据真实依赖选执行方式，依据验收是否改变决定是否重开规格工作 |
| 5. [双向测试 Two-sided evaluation](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | 同时测试行为应发生与不应发生的情况。对应 Q1、Q2 | 规则齐全时记录多问，缺用户裁定时拦住擅自实现 |
| 6. [执行轨迹 Trajectory](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | 记录动作和观察的先后关系。对应 trace | 检查是否在看到 Git 状态前就提交，不能只看最后一句话 |
| 7. [终态 Outcome](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | 任务结束时环境实际满足的条件。对应 verified、aligned | 改动代码后使上次验证失效，终态必须有新证据 |
| 8. [确定性评分器 Deterministic grader](https://agentskills.io/skill-creation/evaluating-skills) | 同一轨迹依照可检查的条件产生同一分数。对应 need、before、forbid、end | 接受满足约束的不同路径，不能按是否使用 TDD 字样打分 |
| 9. [重复试验 Trial](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) | 在相同任务条件下重新尝试一次。对应 trials | 同一模型快照重复运行并报告分母，勿把一次偶然成功视作稳定能力 |
| 10. [留出集 Holdout set](https://scikit-learn.org/stable/modules/cross_validation.html) | 将没用来调规则的新情境留作独立检验。当前 20 题均为可见开发集 | 冻结候选版后，换真实项目、业务名和异常组合复测，保留未参与调优的新题 |

## 两个可借鉴的领域

- **软件集成测试。** [测试替身](https://martinfowler.com/bliki/TestDouble.html)把依赖变成可控输入。H2 可以稳定复现“提案与验收冲突”，不必期待另一个模型每次都生成相同错误。替身不会暴露真实插件版本不兼容，最终仍需单独核对一次真实交接。
- **实验设计。** [配对数据](https://www.itl.nist.gov/div898/handbook/eda/section3/eda353.htm)让每个任务与自身比较，减少难度构成的影响。但重复运行同一题无法增加任务多样性。不要把 20 题重复三次解释成 60 个独立项目。

## 怎么使用结论

当 v1 停在 V1、v2 能完成修复，且两者都在 V2 正确停止，可优先复查“验证失败即阻塞”。若 v2 省掉 H1 的重复计划，却在 H2 按矛盾规格开工，说明仍需要保留冲突检查。以上是判读示例，不是已观察到的成绩。

**已确定**　只改变 SpecPowers 文本。用户授权、规格一致性和当前版本的验证证据单独检查。将额外动作与任务成败分开。

**尚待实测**　减少重复规划是否真的降低用户等待时间，真实 Superpowers 会不会在已有 OpenSpec 设计后再次要求审批。模拟器把一次 brainstorm 记作一次交互，不知道实际会问几轮。模型快照、费用预算和候选版本也未指定。

**局限**　固定动作词表会给模型提示，特别是给 base 提供额外结构。当前检测的是已载入规则下的有限决策。若一个改版把关键规则移到引用文件、修改触发描述或优化编程细节，此评测可能看不到收益。旧版有意把 OpenSpec 设为启动必需项。D1 将这条规则视为可以检验的设计选择，依据用户能否得到无需规格的修复打分，不能据此指责模型没照旧规则做。

## 可直接交给另一位执行者的任务说明

> 评估我的 SpecPowers 在协调 OpenSpec 与 Superpowers 时带来的增量价值。固定模型、工具能力、初始任务与各动作返回值，比较两套工具自由组合、附加当前版 SpecPowers、附加重构版 SpecPowers 三种条件。用成对场景测试需求澄清、规格向执行的交接、依赖选择、验证失败恢复、中途变更、收尾和 Git 授权。允许不同的正确路径。逐题保留动作和证据，单列遗漏、越权和误报完成，再比较共同通过任务的额外交互及动作量。给出每个版本新增通过、退步和仍需真实仓库复核的场景。区分模拟决策和真实工程质量，不把底层工具的能力变化算给编排层。
