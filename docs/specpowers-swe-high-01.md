# SpecPowers × SWE-Skills-Bench 首轮实测

2026-12-30，北京时间。**已完成 1 道三组对照和第 2 道的 V1，合计 4/9 份开发结果。** 暂停追加模型请求。第一题上游分数相同。V2 额外覆盖了 pytest 本身支持的一种输入，值得另外复测。样本不足以判断整体优劣。

**基线更正**　本轮 Base 收到了明确的工具使用指令。其记录不能用来估计相对裸模型的提升。见[证据和接续条件](specpowers-handoff.md#base-拿到了什么)与[可复核快照](../evals/specpowers/results/README.md)。

## 实验进度

| 目标仓库与上游批次 | 原仓库 | Base | V1 | V2 |
|---|---:|---:|---:|---:|
| [pytest 节点 ID 解析与补测](https://github.com/ControllableModel/SWE-Skills-Bench/blob/4d3450d9216a590a8726fcb3604b5143daca776b/tasks/batch1/pytest-plugin-development.md) · batch1 | 0/22 | 22/22 | 22/22 | 22/22 |
| [Boltons 缓存重构](https://github.com/ControllableModel/SWE-Skills-Bench/blob/4d3450d9216a590a8726fcb3604b5143daca776b/tasks/batch3/python-anti-patterns.md) · batch3 | 10/13 | 待跑 | 13/13 | 待跑 |
| [HTTPX 重试与熔断](https://github.com/ControllableModel/SWE-Skills-Bench/blob/4d3450d9216a590a8726fcb3604b5143daca776b/tasks/batch6/python-resilience.md) · batch6 | 0/16 | 待跑 | 待跑 | 待跑 |

原仓库指未作任何解题修改的快照。Base 在共同工具提示下实际开发，脚本未向该组追加 SpecPowers 正文。分母是该题的隐藏测试项数，已完成的每题每组各运行一次。筛选时，Boltons batch1 原仓库就通过了 10/10，故在解题前改选 batch3。HTTPX 选用同时要求实现、状态切换与测试的 batch6。未把待跑组当作失败，也未将不同题目测试数相加排名。

## 第一题的差异

| 观测 | Base | V1 | V2 |
|---|---:|---:|---:|
| 补丁中的实现行数 | 49 | 54 | 60 |
| 独立复跑候选人编写的测试 | 48 通过 | 51 通过 | 46 通过 |
| 运行秒数 | 232.0 | 208.6 | 244.2 |
| 输入与输出 token，含缓存 | 983,599 | 563,295 | 691,828 |
| 扣除缓存输入后剩余 token | 52,148 | 41,647 | 48,675 |

三组只新增题目指定的实现与测试文件。三组执行记录都能看到先写测试、行为断言失败、随后实现并通过。核对时排除了仅因模块不存在而无法收集测试的情况。耗时受并发、网络和缓存影响，token 是 CLI 各次交互的累计值，不能直接折算为费用。

**额外发现，未计入上游评分。** [pytest 原仓库的参数化用例](https://github.com/pytest-dev/pytest/blob/916a7598e51d321abddb851bc9ed356bf11b0534/testing/test_main.py#L241-L250)把 `src/pkg/test.py::test[a::b]` 中的 `[a::b]` 当作完整参数。用同一输入调用三份补丁中的 `split_nodeid`，Base、V1 得到两个名称片段 `["test[a", "b]"]`，V2 得到一个完整片段 `["test[a::b]"]`，并为类似场景补了测试。该细节未在任务要求中明确，属阅读补丁后的独立复核。若要验证是否可归因于 V2，下一轮应事先锁定新的仓库边界样例，并在多个任务上重复。

V2 把解析约定和复验命令写进测试模块说明，遵守了两文件范围。它没有单独的变更文档，本题无法充分评测跨会话追踪或中途改需求。尽管 V2 的候选用例数最少，仍覆盖了上述特例，测试数量不宜单独用作质量排名。

可查看 [Base 补丁](../evals/specpowers/results/swe-01/pytest/base/attempt-1/changes.patch)、[V1 补丁](../evals/specpowers/results/swe-01/pytest/v1/attempt-1/changes.patch)、[V2 补丁](../evals/specpowers/results/swe-01/pytest/v2/attempt-1/changes.patch)。

## 第二题与暂停依据

V1 只改动 `boltons/cacheutils.py` 和 `tests/test_cacheutils_refactor.py`。相对原仓库，新增的三个通过项是重构测试文件存在、公开方法类型注解和新增测试通过。额外在隔离环境运行完整 `tests/`，原仓库 431 项通过，V1 498 项通过。详见[原仓库缺项](../evals/specpowers/results/swe-01/boltons/original/score.json)、[评分](../evals/specpowers/results/swe-01/boltons/v1/score.json)、[回归结果](../evals/specpowers/results/swe-01/boltons/v1/probe.json)和[补丁](../evals/specpowers/results/swe-01/boltons/v1/attempt-1/changes.patch)。

V1 此题耗时 303.8 秒，累计 1,215,797 token，扣除缓存输入后为 70,463。账号 5 小时额度在本轮开始时剩 88%，第一题结束剩 40%，第二题 V1 结束剩 19%，周额度剩 57%。额度为账号共享读数，包含本对话与其他使用，不能精确归到某一个模型进程。考虑到一组运行期间已下降 21 个百分点，暂停在完整结果边界。未自动预约或启动后续请求。

## 复现与续跑

固定 [SWE-Skills-Bench 4d3450d](https://github.com/ControllableModel/SWE-Skills-Bench/tree/4d3450d9216a590a8726fcb3604b5143daca776b)，使用已登录的 Codex CLI 0.180.0，指定 `gpt-6.3-astra`、`high`。沿用 V1 提交 `45a15ca` 与 V2 首版。三组都收到 OpenSpec、Superpowers、code-simplifier 的使用指令，Base 确实读取了这些工具说明。比较范围限于共同提示下追加不同规则的结果。实际会话可见的全局 Skill 清单未留存。未混入上一轮 low 模拟数据。

因 Docker 服务未运行，本轮采用本机隔离副本和受限评分沙箱。所有组都先独立实现，再在干净快照中应用补丁评分。使用上游原题和隐藏测试，唯一修改是将评分器固定的容器路径映射到对应副本。通过提示词注入规则，未测原生触发率。这是本地适配结果，不能直接对照官方榜单。[环境、限制和准备说明](../evals/specpowers/SWE.md)

完整事件留在原机忽略目录 `evals/specpowers/runs/swe-01/`。继续原协议时，下一个缺口为 Boltons V2。若目标是获取干净基线，另开实验。详见[接续判断](specpowers-handoff.md#接下来怎么选)和[逐组操作](../evals/specpowers/SWE.md#继续原实验)。
