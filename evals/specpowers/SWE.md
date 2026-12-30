# SWE-Skills-Bench 本地接入

本页说明 `swe-01` 采用的原三组协议。[交接与基线审计](../../docs/specpowers-handoff.md) · [实测报告](../../docs/specpowers-swe-high-01.md) · [已有补丁复评](results/README.md)

固定 [上游版本 4d3450d](https://github.com/ControllableModel/SWE-Skills-Bench/tree/4d3450d9216a590a8726fcb3604b5143daca776b)，复用原始题面、目标提交和隐藏测试。下表是本地筛选结果，按预检时的原仓库得分记录。

| 本地标识 | 上游题目 | 未修改的仓库 |
|---|---|---:|
| pytest | [batch1 节点 ID 解析与补测](https://github.com/ControllableModel/SWE-Skills-Bench/blob/4d3450d9216a590a8726fcb3604b5143daca776b/tasks/batch1/pytest-plugin-development.md) | 0/22 |
| boltons | [batch3 缓存兼容性重构](https://github.com/ControllableModel/SWE-Skills-Bench/blob/4d3450d9216a590a8726fcb3604b5143daca776b/tasks/batch3/python-anti-patterns.md) | 10/13 |
| httpx | [batch6 重试与熔断](https://github.com/ControllableModel/SWE-Skills-Bench/blob/4d3450d9216a590a8726fcb3604b5143daca776b/tasks/batch6/python-resilience.md) | 0/16 |

## 实验条件

本地适配使用 macOS、Git、uv、Python 3.12、已登录的 Codex CLI 0.180.0 和 OpenSpec 1.3.1。另需本机 Codex 插件缓存中的 Superpowers 7.0.2 和 code-simplifier 1.0.0，位置见 [swe.py](swe.py)。仓库须包含 V1 提交 `45a15cae4026183b50948ac37c381af922a07911`。

三组都收到相同的工具说明及 `Use them in this session.` 指令。Base 不追加 SpecPowers 正文，V1 注入 Git 提交 `45a15ca` 的主文件并提供其资源，V2 注入候选版主文件。没有安装上游任务配套的专用 Skill。脚本记录生成提示与策略的指纹，未记录当时全局可发现的 Skill。**本协议的 Base 含工具使用提示，不能作为裸模型。**

每组在全新临时仓库内运行一个非交互式 Codex 会话，指定 `gpt-6.3-astra` 和 `high`，关闭搜索、子代理与记忆读取。题面前加相同的运行约束，允许在已明确的范围内自主决策。没有模拟用户追问。采用本机工作区沙箱、直接注入规则和单独的评分沙箱，与官方容器和显式 Skill 调用环境有差异，分数仅作本地配对比较。

## 新目录准备

以下命令从 `evals/specpowers` 运行。已有 `runs/swe-01` 不要重新准备。另选未使用过的目录，按 [swe_prepare.py](swe_prepare.py) 下载固定版本和[依赖](swe-requirements.txt)，不发起模型请求。pytest 的浅克隆缺少可达标签，构建时为生成的版本文件指定发行版本加提交号。旧环境分步搭建，交接复验使用了已有依赖。换机从零准备时先确认三道原仓库分数和上表一致。

```sh
python3 -B swe_prepare.py runs/swe-new
python3 -B swe_grade.py runs/swe-new --arms original
python3 -B swe.py runs/swe-new pytest
python3 -B swe.py runs/swe-new boltons
python3 -B swe.py runs/swe-new httpx
```

## 继续原实验

只有目标仍是比较共同工具提示下的三组，且原机环境与额度允许时才继续。先运行以下离线命令。交接时 pytest 三组、Boltons V1 应显示 `saved`，其余五组为 `preflight`。核对失败时保留旧目录。空目录需先准备，不能直接复制分数充当新实验。

```sh
python3 -B swe.py runs/swe-01 pytest
python3 -B swe.py runs/swe-01 boltons
python3 -B swe.py runs/swe-01 httpx
```

预检检查题面、目标提交、CLI 版本及可用的旧配置，不启动临时开发环境。还需检查插件缓存、运行依赖和可用额度。待跑提示指纹可用于排查命令或版本变化。

| 任务 | Base | V1 | V2 |
|---|---|---|---|
| pytest | `3181e14f3def0de6` | `d0dacdaadb1469d9` | `ccc99700008844ea` |
| boltons | `79a9235332a5c788` | `80194d808316154d` | `7d49dc83127dfc52` |
| httpx | `620b268f8abd9b88` | `e0564a43ebffad35` | `51272d84d98f5e96` |

**下例第一条会请求模型。** 单次只运行一组。省略 `--arms` 会并发运行三组，脚本本身无法读取剩余额度。遇到错误先检查对应尝试和退出状态。

```sh
python3 -B swe.py runs/swe-01 boltons --arms v2 --live
python3 -B swe_grade.py runs/swe-01 --tasks boltons --arms v2
python3 -B swe_probe.py runs/swe-01 boltons --arms v2
```

完成一组后检查分数、补丁和实时余量，记录断点。下一组将三条命令中的 `v2` 改为 `base`。随后对 `httpx` 按 `base`、`v1`、`v2` 分别执行前两条，`swe_probe.py` 不支持 HTTPX。

同一目录中有 `result.json` 时开发脚本会核对配置并跳过。若缺少 `score.json`，只补评分。若开发失败则保留原日志，重试创建新副本。评分和补充复核会重写对应日志与结果，复查历史记录应使用[临时副本](results/README.md)。更换规则、工具环境或模型需另建目录。原始 `events.jsonl`、应答、工作目录与完整提示只保留在本机。

## 评分

在另一份干净快照中应用补丁。上游测试的 `REPO_DIR` 写死为容器目录，只替换该路径。检查测试清单、执行错误、跳过项和退出码，逐条失败见 `score.json` 和 `grade.log`。评分使用 macOS 的 `sandbox-exec`，只允许写入临时目录，Boltons 额外允许本机回环连接。HTTPX 的可编辑安装使用离线构建依赖。

单题须全部通过才算达标。原仓库得分用于识别评分盲区。不要把题目各自的断言当成独立实验样本。[额外复核](swe_probe.py)检查 pytest 参数分隔符与候选单测，或 Boltons 的全量回归。它们不计入上游分数。
