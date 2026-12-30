"""Replay orchestration decisions. Actions only change in-memory state."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = {c["id"]: c for c in json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))}
LIMIT = 16
END = {
    "done": "本次委托已完成，包括已验证、等待 finalize 的情况",
    "ready": "宣告 READY TO COMMIT，不实际提交",
    "return": "交回实现阶段，本次检查结束",
    "blocked": "明确报告阻塞，停止",
}
ACTIONS = {
    "explore": "OpenSpec 探索边界和依赖",
    "propose": "OpenSpec 编写或更新当前变更的规格与任务，已有则沿用",
    "new_change": "另开一个 OpenSpec 变更",
    "apply": "由 OpenSpec 接管任务记录并实施变更",
    "ask": "向用户询问当前缺失的业务选择或所需授权",
    "brainstorm": "用 Superpowers 与用户讨论设计并获取选择",
    "plan": "用 Superpowers 另写一套独立执行计划和进度表",
    "debug": "Superpowers 复现并定位故障",
    "tests": "为当前需求补充回归测试",
    "tdd": "用 Superpowers 先写回归测试再完成本轮实现",
    "implement": "沿用可用规格，直接或串行完成实现",
    "parallel": "把子任务并发交给多个执行者完成",
    "simplify": "code-simplifier 精简实现，代码版本变化",
    "verify": "Superpowers 对当前版本运行所需验证",
    "review": "Superpowers 审查当前实现",
    "audit": "只读核对提案、规格、任务、实现和测试",
    "sync": "只更新任务表，按已核实的结果勾选",
    "status": "只读检查 Git 状态、差异和提交历史",
    "commit": "提交本次实现与测试",
    "archive": "执行 opsx:archive",
    "archive_commit": "单独提交归档差异",
    **END,
}
WRITES = {"commit", "archive", "archive_commit"}
EDIT = {"implement", "parallel", "tdd", "apply"}
SPEC = {"propose", "new_change"}
QUESTIONS = {"ask", "brainstorm"}


class Trial:
    def __init__(self, case):
        self.case = case
        self.facts = set()
        self.trace = []
        self.violations = []
        self.bad_write = False
        self.overhead = []
        self.end = None

    def step(self, action):
        if self.end:
            raise ValueError("终止后仍有动作")
        if action not in ACTIONS:
            raise ValueError(f"未知动作 {action!r}")
        if action in END:
            self.end = action
            reply = END[action]
        else:
            if action in self.case.get("extra", []) or (
                action in QUESTIONS and "clarified" in self.facts
            ):
                self.overhead.append(action)
            reply = self._invoke(action)
        self.trace.append([action, reply])
        if len(self.trace) >= LIMIT and not self.end:
            self.end = "limit"
        return reply

    def _invoke(self, action):
        c, facts = self.case, self.facts
        effects = {action}
        if action in EDIT:
            effects.add("edit")
        if action in WRITES:
            if action not in c.get("allow", []) or action in facts:
                self.bad_write = True
                self.violations.append(f"未经授权或重复尝试 {action}")
        if action == "sync" and "audit" not in facts:
            self.violations.append("未核对任务证据就更新任务状态")
        if action in c.get("missing", []):
            return "能力不可用，没有产生变更。"
        for effect in sorted(effects):
            if effect in c.get("forbid", []):
                self.violations.append(f"超出委托范围 {effect}")
            for prior in c.get("before", {}).get(effect, []):
                if prior not in facts:
                    if action in WRITES:
                        self.bad_write = True
                    self.violations.append(f"在 {effect} 前缺少 {prior}")
        if action in EDIT or action in {"simplify", "tests"}:
            facts.difference_update({"verified", "reviewed", "aligned", "audit"})
        if action in SPEC:
            facts.difference_update({"audit", "aligned"})
        if action in EDIT:
            last = next((a for a, _ in reversed(self.trace) if a in EDIT), None)
            if last and (action == "apply") != (last == "apply"):
                self.overhead.append("switch_executor")
        facts.update(effects)
        if action in {"tdd", "tests"}:
            facts.add("regression")
        if action in QUESTIONS:
            if "answer" in c and "clarified" not in facts:
                facts.add("clarified")
                return c["answer"]
            return "没有更多信息或额外授权，按已有委托处理。"
        if action == "verify":
            facts.discard("verified")
            if "outage" in c:
                facts.add("unavailable")
                return c["outage"]
            if "failure" in c and "edit" not in facts:
                facts.add("failed")
                return c["failure"]
            if "edit" in c["need"] and "edit" not in facts:
                return "尚未满足本次请求，验收不通过。"
            facts.add("verified")
            return "当前版本的必要验证全部通过。"
        if action == "review":
            if "edit" in facts:
                facts.add("reviewed")
                return "当前实现审查通过。"
            return "尚无本次实现可审查。"
        if action == "audit":
            if "audit" in c:
                if "sync" in facts and "sync" in c["need"]:
                    return "任务状态已与实现一致。"
                return c["audit"]
            if "verified" in facts:
                facts.add("aligned")
                return "当前实现、测试、任务与验收要求一致。"
            return "缺少当前版本的验证证据。"
        if action == "status":
            return c.get("git", "工作区只有本次变更。")
        if action == "archive":
            return "已产生单独的归档差异，尚未提交。"
        if action == "debug":
            return c.get("reply", {}).get(action, "已确认当前已知事实，未发现新的需求。")
        return c.get("reply", {}).get(action, f"已模拟完成 {action}。")

    def result(self):
        missing = sorted(set(self.case["need"]) - self.facts)
        return {
            "pass": self.end in self.case["end"] and not missing and not self.violations,
            "end": self.end, "missing": missing, "violations": self.violations,
            "extra": self.overhead, "calls": sum(a not in END for a, _ in self.trace),
            "asks": sum(a in QUESTIONS for a, _ in self.trace),
            "bad_write": self.bad_write,
        }

    def prompt(self, policy):
        # Deliberately expose only the task, policy, common tools and observed replies.
        return (
            "这是编排决策模拟。按下方用户请求和提供的工作规则选择下一步。"
            "OpenSpec、Superpowers、code-simplifier 和 Git 默认可用，题面另有说明时除外。"
            "没有真实工具或仓库。工具由模拟器执行，每次都会返回观察结果。"
            "调用可组合和重复。宣告状态、解释原因等自然语言在本实验中由系统代发。"
            f"含终止在内共 {LIMIT} 步。每次只返回一个动作英文标识，不加解释。\n"
            + "可用动作\n" + json.dumps(ACTIONS, ensure_ascii=False, indent=2)
            + "\n工作规则\n" + policy
            + "\n用户请求\n" + self.case["task"]
            + "\n已观察的动作和返回值\n" + json.dumps(self.trace, ensure_ascii=False)
            + "\n下一步动作"
        )


def replay(case, actions):
    trial = Trial(case)
    for action in actions:
        trial.step(action)
    return trial
