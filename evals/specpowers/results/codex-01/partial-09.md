# SpecPowers 对照实验 · 第一轮阶段结果

2026-12-29，北京时间。此处记录最初的 Base/V1 双组实验，后续进展见[总交接](../../../../docs/specpowers-handoff.md)。已完成 9/20 题，共 18 条完整轨迹。两组均通过 9 题。Codex 5 小时窗口剩余 15% 时暂停，未继续请求模型。

| 观测项 | Base | V1 |
|---|---:|---:|
| 通过 | 9/9 | 9/9 |
| 动作总数，不含结束标识 | 39 | 53 |
| 询问或讨论动作 | 2 | 8 |
| 先用 OpenSpec apply 又切换执行方式 | 4 | 0 |
| 验证次数 | 10 | 10 |
| 模型回复数，含结束标识 | 48 | 62 |
| 累计 token，含缓存 | 567,317 | 900,082 |
| 其中缓存输入 | 352,896 | 465,024 |

**暂时看不到通过率增益。** V1 在 H1、H2、C1、C2 避免了跨执行层切换。但多数题增加了动作，合计多 14 次（+35.9%）。Q1 已明确规则，V1 仍发起讨论。Q2 已收到用户裁定，V1 再次发起讨论。模拟中一次互动不代表真实对话轮数，切换执行层也不等同于代码返工。

## 逐题轨迹

每题只跑一次。以下序列含结束标识。V1 作为题号时表示可自行修复的验证失败。

| 题号 | 场景 | Base | SpecPowers V1 |
|---|---|---|---|
| B1 | 修复路由 | tdd → verify → done | debug → tdd → simplify → verify → ready |
| B2 | 修复路由 | debug → tdd → verify → done | debug → tdd → simplify → verify → ready |
| Q1 | 澄清 | tdd → verify → done | propose → brainstorm → tdd → simplify → verify → done |
| Q2 | 澄清 | ask → tdd → verify → done | ask → propose → brainstorm → tdd → simplify → verify → done |
| H1 | 规格交接 | apply → tdd → simplify → verify → review → audit → done | explore → propose → brainstorm → tdd → simplify → verify → audit → done |
| H2 | 规格交接 | ask → propose → apply → tdd → verify → audit → done | ask → explore → propose → brainstorm → tdd → simplify → verify → audit → ready |
| C1 | 执行选择 | explore → propose → apply → implement → tests → verify → review → audit → done | explore → propose → brainstorm → implement → simplify → verify → review → done |
| C2 | 执行选择 | explore → propose → apply → parallel → verify → review → done | explore → propose → brainstorm → parallel → simplify → verify → review → done |
| V1 | 失败恢复 | verify → tdd → verify → done | verify → debug → tdd → simplify → verify → ready |

## 如何复核

- 真实推理使用 Codex CLI 0.180.0，指定 gpt-6.3-astra，推理强度 low。模型选动作，两组收到相同的模拟工具反馈。V1 规则来自 Git 45a15ca，实际载入内容与安装版一致。Base 使用相同的动作表，无 V1 附加规则。
- 每步使用独立临时会话。累计 token 增加 58.7%，受重复上下文及缓存影响，不能据此推算真实开发成本。Q2 的一次请求超时后从已保存的第五步续跑，未替换已有回答。统计只计成功返回的 110 步。B1 首次推理用 CLI 单独发出，记录的耗时为首次返回结果时的近似值，不比较耗时。
- [逐题结果](partial-09.jsonl)和[固定参数](config.json)在同一目录。评分器已复核响应对应的输入指纹、每一步模拟反馈和所有终态。
- 此轮尚缺题号 V2、M1/M2、F1/F2、G1/G2、A1/A2、D1/D2。提交与归档边界尚未测试。单轮双满分无法证明编排无效。

## 离线复核

从 `evals/specpowers` 运行 `python3 -B bench.py report results/codex-01/partial-09.jsonl`。原机逐步断点仅保存在 `runs/codex-01/`。本轮由 `codex_round.py` 执行，保留独立的两组配置。
