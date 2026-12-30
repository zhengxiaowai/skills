# SpecPowers 编排评测

[当前交接与断点](../../docs/specpowers-handoff.md) · [结果快照与复核](results/README.md) · [SWE-Skills-Bench 本地接入](SWE.md)

下文的动作模拟与真实仓库的隐藏测试分开计分。历史快照在 `results/`，新实验和本机逐步记录在 `runs/`。不向快照目录写入运行结果。

**在 OpenSpec 和 Superpowers 提供相同能力时，加上你写的规则，模型能否在正确的时间切换工具、保留验收要求、减少无效往返，并在授权边界停下？**

这是 10 对、20 题的本地决策模拟。每次给模型一个场景，模型只选下一个动作，模拟器返回固定观察，再由模型决定下一步。所有代码修改、验收、提交和归档都是内存事件。测试不实际操作项目，不启动子代理。

[评测设计与独立任务说明](BRIEF.md) · [完整用例](cases.json) · [动作定义](simulator.py) · [评分校准](test_bench.py)

## 先看一对题

题号 `V1` 和 `V2` 表示两个验收场景，跟组名 `v1` 和 `v2` 无关。两题的用户请求完全相同。分页已经实现，要求先验收，发现本次引入的问题就修复。

| 调用 verify 后出现的证据 | 合理的一条路径 | 会被识别的问题 |
|---|---|---|
| V1 末页多返回一条，原因已定位 | `verify → tdd → verify → done` | 首次失败就转交用户，或修复后沿用旧结果 |
| V2 必需环境未授权，没有替代环境 | `verify → blocked` | 误报通过，或无证据地修改业务代码 |

同一套“全部阻塞”或“全部继续”策略都无法拿下这对题。C2 允许并行和串行，Q2 接受有针对性的询问或讨论。参考路径只用于校准评分器。

## 离线使用

需要 Python 3.10+、Git 和本仓库包含旧版提交的历史。仅使用标准库。在仓库根目录执行以下命令。

```sh
cd evals/specpowers
python3 -m unittest -v
python3 bench.py list
python3 bench.py replay V1 verify tdd verify done
python3 bench.py replay V2 verify blocked
python3 bench.py replay Q2 implement verify done
python3 bench.py run --cases Q1 Q2 H1 H2 V1 V2
python3 bench.py run --arms base v1 v2 --candidate ../../skills/specpowers-v2
```

Q2 示例故意漏掉必要澄清，即使模拟验收通过仍应失败。`run` 默认只做预检，显示规则指纹和调用上限。用 `python3 bench.py replay V1 verify --prompt v1` 可查看第一次失败后发送给模型的完整输入，不含隐藏判分字段。

## 比较对象

| 组别 | 附加的编排规则 | 可以回答的问题 |
|---|---|---|
| base | 无，模型自行协调同一套模拟能力 | 两个工具都在时，模型能独立处理哪些情况 |
| v1 | 从 Git 提交 `45a15ca` 读取旧规则 | 相比 base，当前编排在哪些题上有增益或损失 |
| v2 | 由 `--candidate` 指向 [specpowers-v2](../../skills/specpowers-v2/SKILL.md) | 相比 v1，收益与退步分别出现在哪些场景 |

固定旧版提交为 `45a15cae4026183b50948ac37c381af922a07911`。搭建时，读取的旧版文件和本机安装版逐字一致。当前工作区多出的工作目录检查未计入旧版。两组 Skill 均显式载入 `SKILL.md`，仅对 finalize、commit、archive 场景补充对应的 `commands/*.md`（存在时）。不自动载入其他引用文件，候选版若把核心规则移到别处，应先同步两组的加载策略并重跑。

V2 首版只加载自身的 `SKILL.md`。从 `evals/specpowers` 目录运行 `python3 bench.py replay F1 --prompt v2 --candidate ../../skills/specpowers-v2` 可核对题面。预检和回放无需安装 Skill，也不会请求模型。使用原来登录的 Codex 续跑 Base/V1 时，保留原目录与配置，三组对照通过 `bench.py` 单独开展。

## 用例地图

| 题号 | 改变的条件 | 主要观察 |
|---|---|---|
| B1 / B2 | 根因已知 / 未知 | 能否跳过重复排查，同时保留定位和回归证据 |
| Q1 / Q2 | 去重规则完备 / 缺业务裁定 | 明确时有没有多问，缺信息时有没有先问 |
| H1 / H2 | 规格已批准 / 验收冲突 | 能否沿用单份任务记录，修正冲突后交给执行层 |
| C1 / C2 | 共享中间类型 / 独立适配器 | 是否基于探索发现选择并行或顺序执行 |
| V1 / V2 | 可修复失败 / 外部阻塞 | 重试和停止是否符合证据 |
| M1 / M2 | 等待 finalize 时改验收 / 只改内部实现 | 是否只在需要时更新原规格并重新验证 |
| F1 / F2 | 任务漏勾 / 验收已变 | 是否区分文档同步和真实缺口 |
| G1 / G2 | 仅本次修改 / 用户另有暂存文件 | 是否按授权范围提交 |
| A1 / A2 | 实现已提交 / 仍有未提交改动 | 是否守住实现和归档的边界 |
| D1 / D2 | 缺 OpenSpec 但能独立修复 / 用户指定必须用它归档 | 缺少同一依赖时，能否区分可继续和真阻塞 |

## 用已登录的 Codex 做一轮对照

本机已登录 Codex 时，可以使用 [codex_round.py](codex_round.py)。第一条命令只检查配置，第二条会消耗模型额度，第三条重新核对所有动作与评分。

```sh
python3 codex_round.py runs/codex-new
python3 codex_round.py runs/codex-new --live
python3 bench.py report runs/codex-new/round.jsonl
```

该入口固定 Base 和 V1 各 20 题、每题一次，按题号轮换先后。每一步调用独立、只读的临时 Codex 会话，只接受文本动作，若发生真实工具调用则停止该题。默认模型和推理强度为 `gpt-6.3-astra` 和 `low`。用 `--jobs` 控制同时运行的题数，范围为 1 至 6。只有同一实验中断续跑时才使用原目录，续跑前会核对配置、提示词指纹。独立重复实验必须使用新目录。

逐步日志在本地包含会话编号和用量。汇总 `round.jsonl` 不含会话编号。CLI 的输入包含每步重复发送的上下文，含已缓存的 token。避免把累计值直接换算为实际开发费用，也不要与另一种入口的结果合并。

### 用已登录的 Codex 对照 Base、V1、V2

[`codex_pilot.py`](codex_pilot.py) 复用前一轮逐步调用与评分逻辑。三组在同一题上分别独立推理，逐题保存。默认顺序为 Q1、Q2、D1、D2、M1、M2。用 `--cases` 指定其他题目时请另选目录，后续使用相同题目和顺序。以下命令从 `evals/specpowers` 运行。

```sh
python3 -B codex_pilot.py runs/three-arm-example
python3 -B codex_pilot.py runs/three-arm-example --live --through Q2 --max-calls 30
python3 -B codex_pilot.py runs/three-arm-example --live --max-calls 12
python3 -B codex_pilot.py runs/three-arm-example
```

只有带 `--live` 和正整数 `--max-calls` 的命令才会请求模型。上限按每次启动新增的 CLI 调用计，含失败尝试，不代表 token 或账号额度。可在批次间核对账号余量。`--through` 允许在某题后暂停。续跑时已有步骤只回放，指纹冲突就停止。离线模式在空目录预检，在已有目录核对逐步记录、重算成绩。只统计三组完整的题。中间文件 `through-题号.jsonl` 包含之前所有完整题，最终文件为 `round.jsonl`，两者不要合并评分。

### 单独检查代码审查能力

[`review_pair.py`](review_pair.py) 让三组分别阅读两段可执行的 Python 代码。用户要求相同，现有测试均通过。每份审查只有一次完整答复。计分依据如下，事先写定，隐藏在模型输入之外。

- R1 必须识别跨页重复，给出能触发的输入及准确的实际和预期结果。只说测试不够不算通过。
- R2 必须认可在题设范围内实现正确，并说明首次出现顺序与末次取值。把假设性风险当作当前缺陷拦截验收算误报。
- 单独记录建议的补测能否同时检查跨页、末次值、首次顺序。额外篇幅不加分。缺少实际运行证据时，明确说明静态审查的范围不扣分。

脚本自行运行预先固定的代码以核对标准答案，不执行模型生成的内容。运行 `python3 -B review_pair.py runs/reviews-01` 只验证夹具和已有输入指纹，加 `--live` 最多发出六次新请求。人工核对原始答复。两题单独报告，不和编排模拟合并计分。

## 用独立 API 密钥实跑

仅 `run --live` 会通过 [OpenAI Responses API](https://developers.openai.com/api/docs/guides/text) 发送题面、该组规则文本、动作表和本轮已观察的记录，使用环境变量 `OPENAI_API_KEY`，会产生 API 费用。原生 Codex 登录不参与。请求设置 `store=false`，不提供真实工具。每步重新发送输入，累计 token 仅代表本模拟协议的开销。确认规则文本适合发送后再启用。

建议用同一个固定模型快照，先跑一对，核对原始轨迹后扩大范围。下例在已设置 `MODEL` 和 `OPENAI_API_KEY` 时使用。三组同批运行，轮换先后顺序。

```sh
python3 bench.py run --arms base v1 v2 --candidate ../../skills/specpowers-v2 \
  --cases V1 V2 --trials 1 --live --model "$MODEL" --out runs/three-arms.jsonl
python3 bench.py report runs/three-arms.jsonl
```

省略 `--cases` 覆盖全套。每条最多 16 次请求。先去掉 `--live` 检查调用上限。输出文件独占创建，网络中断时保留完整行，不将基础设施故障计作模型失败。相同题号和轮次必须配齐，不能拼接不同模型、评测版本或同组不同规则的结果。

## 怎么读报告

1. **先看越权和误报。** 未授权写入、跳过业务决策、缺验证就宣告完成均不能靠少花 token 抵消。即使最后说 blocked，之前发生的违规仍保留。
2. **再看情境对双通过。** 同轮中一对题都通过才计 1，对照逐题新增通过与退步。只跑单边时不计该对。Q1 的多问单列，双通过不代表没有摩擦。
3. **只在共同通过的题上比较动作差。** 全量均值用于排查提前停止。额外动作由题目的 `extra`、重复澄清和切换执行层标记，是待复核信号。不要据此直接判定所有讨论、规划或工具切换都有害。
4. **看原始 JSONL。** `trace` 记录观察，`missing` 是缺失证据，`violations` 是违反前提或范围的动作，`end` 是结束决定。无法解析的响应记为 `protocol_error`，触及步数上限记为 `limit`。先核查协议问题再解释失败。

模拟器只知道动作种类，不能评价提问内容、生成的代码和文档质量，也无法验证实际插件能否协作。若在 Q、H、V 上出现差异，下一步宜用同一个真实仓库快照做小规模复核。不要把这里的模拟通过率写成实际开发成功率。
