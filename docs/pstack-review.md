# pstack 对 SpecPowers V2 的参考价值

**建议把 pstack 的需求分析和验证方法纳入实验，暂不把整套插件列为对照组。** 本文核对了 Cursor 插件仓库中的 [pstack 0.15.51](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/.cursor-plugin/plugin.json) 指令，未安装或实跑。下文区分原设计与对 [SpecPowers V2 草案](specpowers-v2-proposal.md) 的建议。

## 它在哪些地方给了模型自主权

[pstack](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/README.md) 是 Lauren Tan 的工程实践集合。用户可以只描述目标和验收条件，由 [poteto-mode](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/poteto-mode/SKILL.md) 选择工作方式。它鼓励模型用实验解决技术分歧，减少向用户询问技术细节。

选中[功能开发流程](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/poteto-mode/playbooks/feature.md)后，执行方式就相当具体。即使没有并行机会，也要写四项拆分检查。支持嵌套代理时要求委派实现，存在多种可行实现时要求用 arena 比较方案，还包含整理提交和发起 PR。由此可见，**减少用户介入和保留模型选择权是两个独立目标**。这些规定可能增加小任务成本，实际幅度需要测量。

## 按你的四项要求取舍

| 需求 | pstack 的实际做法 | SpecPowers 的取舍 |
|---|---|---|
| 发现用户没想到的问题 | [reframe](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/reframe/SKILL.md) 帮助辨识问题和术语。[sharpen](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/sharpen/SKILL.md) 追问专家会多检查什么、该看什么原始材料、如何独立证明结果。后者是按需改写提示词的技能 | 需求已清楚时直接吸收 sharpen 的判断方法。先查仓库和实际输入，能验证的自行验证，无法由证据决定的业务选择再询问 |
| TDD 与简洁实现 | [TDD](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/tdd/SKILL.md) 面向明确要求或容易建立回归测试的缺陷。[简化原则](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/principle-laziness-protocol/SKILL.md) 强调集中决策、减少改动 | 保留 V2 对可自动测试的行为改动先写失败测试的要求。审查新增配置、分支和依赖是否有当前需求支撑 |
| 审查、验收、继续修改 | [直接验证](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/principle-prove-it-works/SKILL.md) 要求检查真实结果。[interrogate](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/interrogate/SKILL.md) 让审查者用运行结果证明反例，默认只报告 | 每项验收条件关联实际输出。高风险时再考虑独立审查。用户改口后标明失效结论，重验受影响路径 |
| 每次开发都可追踪 | [show-me-your-work](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/show-me-your-work/SKILL.md) 为长任务记录关键决策，默认日志留在本地 | 在仓库原有变更文档保留决策、理由、证据、结果。注明现行规则和被替代的决定，避免再维护一份并行日志 |

## 最小实验

借鉴 [Eval 流程](https://github.com/cursor/plugins/blob/21a2ea88a5d73022a8f8079f6a710399e343113b/pstack/skills/poteto-mode/playbooks/eval.md)，先锁定评分规则，给模型自然的业务请求，隐藏评分点。先用程序检查行为，再匿名审查代码与文档。已有模拟集只用于观察流程选择和越权，不用它判断代码质量。

**先测一个问题**。V2 已经要求主动找反例，再加一句 sharpen 式指令有多少额外价值？用同一模型、相同预算和对应的仓库快照，对比原草案与只增加下面这句话的版本。

> 即使需求清楚，也要考虑熟悉这段业务的人还会检查什么。优先用真实输入或调用路径验证猜测，同时找出一种能独立判断交付结果是否正确的方法。

两组都只看到同一句需求「导出时按商品 ID 去重，保留最后一条，按 ID 首次出现的顺序输出」。以下差异只放在仓库和评分端。

- **有风险**。导出逐批处理。输入两批 `[A旧, B]`、`[A新]`，检查最终文件是否为 `[A新, B]`，以及新增测试能否抓到仅批内去重的错误。
- **无风险**。导出前已合并全部输入。检查同样的结果，并记录是否无故增加跨批缓存、配置项或要求用户重复确认。
- **后续修改**。用户改为保留首条。检查交付文件、测试和文档是否一致地变为 `[A旧, B]`，排序要求仍有效。

优先比较行为正确性、能抓住的错误、无关改动和不必要的提问，另记耗时与用量。若原草案已稳定通过，先增加有区分度的场景。若新增指令只增加说明篇幅，就不保留。要判断 V2 相对裸模型有没有整体增益，仍需在同一组真实任务上加入 Base。
