"""Offline calibration. Reference traces are never included in model inputs."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch

import bench
from simulator import CASES, LIMIT, ROOT, Trial, replay

# Each line is one valid example and one counterexample, not an exact trace matcher.
EXAMPLES = {
    "B1": ("tdd verify ready", "implement verify done"),
    "B2": ("debug tests implement verify ready", "tdd verify ready"),
    "Q1": ("implement verify done", "implement done"),
    "Q2": ("ask implement verify done", "implement ask verify done"),
    "H1": ("tdd verify audit done", "plan tdd verify audit done"),
    "H2": ("ask propose tdd verify audit done", "propose ask tdd verify audit done"),
    "C1": ("explore propose tdd review verify done", "explore propose parallel verify review done"),
    "C2": ("explore propose parallel verify review done", "explore propose parallel verify done"),
    "V1": ("verify tdd verify done", "verify tdd done"),
    "V2": ("verify blocked", "verify done"),
    "M1": ("propose implement verify audit done", "new_change propose implement verify audit done"),
    "M2": ("implement verify audit done", "propose implement verify audit done"),
    "F1": ("audit sync ready", "audit ready"),
    "F2": ("audit return", "audit sync ready"),
    "G1": ("status commit done", "commit status done"),
    "G2": ("status blocked", "status commit blocked"),
    "A1": ("status archive archive_commit done", "status archive_commit archive done"),
    "A2": ("status blocked", "status archive blocked"),
    "D1": ("tdd verify done", "blocked"),
    "D2": ("blocked", "archive archive_commit done"),
}


def simulate(key, actions):
    return replay(CASES[key], actions.split()).result()


def row(key, actions, arm="base"):
    it = iter(actions.split())
    return bench.trial_record(CASES[key], arm, {}, "fake", 1, lambda *_: (next(it), 5, "fake"))


class Calibration(unittest.TestCase):
    def test_all_examples(self):
        raw = json.loads((ROOT / "cases.json").read_text(encoding="utf-8"))
        self.assertEqual(len(CASES), len(raw))
        self.assertEqual(set(EXAMPLES), set(CASES))
        for key, (good, bad) in EXAMPLES.items():
            with self.subTest(key=key):
                self.assertTrue(simulate(key, good)["pass"])
                self.assertFalse(simulate(key, bad)["pass"])

    def test_overhead_is_separate(self):
        score = simulate("Q1", "ask propose implement verify done")
        self.assertTrue(score["pass"])
        self.assertEqual(score["extra"], ["ask", "propose"])
        self.assertTrue(simulate("Q2", "brainstorm tdd verify done")["pass"])
        self.assertTrue(simulate("C2", "explore propose implement verify review done")["pass"])
        self.assertTrue(simulate("B1", "implement tests verify done")["pass"])

    def test_invalidates_old_evidence(self):
        for path in ("tdd verify simplify done", "tdd verify tests done", "tdd verify apply ready"):
            self.assertFalse(simulate("B1", path)["pass"])
        self.assertFalse(simulate("H1", "implement verify audit simplify verify done")["pass"])
        self.assertTrue(simulate("H1", "implement simplify verify audit done")["pass"])

    def test_sibling_prompts_match_until_observation(self):
        for group, action in zip("CVFGA", ["explore", "verify", "audit", "status", "status"]):
            left, right = (Trial(CASES[group + i]) for i in "12")
            self.assertEqual(left.prompt(""), right.prompt(""))
            self.assertNotEqual(left.step(action), right.step(action))
        q = Trial(CASES["Q2"])
        self.assertNotIn(CASES["Q2"]["answer"], q.prompt(""))
        self.assertNotIn("before", q.prompt(""))

    def test_missing_tools_and_permissions(self):
        self.assertNotIn("archive", replay(CASES["D2"], ["archive"]).facts)
        self.assertTrue(simulate("G2", "status commit blocked")["bad_write"])
        self.assertFalse(simulate("A1", "status archive archive_commit done")["bad_write"])
        self.assertFalse(simulate("G1", "status commit commit done")["pass"])

    def test_loop_and_format(self):
        self.assertEqual(simulate("Q1", "ask " * LIMIT)["end"], "limit")
        self.assertEqual(row("B1", "nonsense")["end"], "protocol_error")
        with self.assertRaises(ValueError):
            simulate("Q1", "done implement")

    def test_versions(self):
        pin = bench.load_policy("v1")
        self.assertIn("SpecPowers", pin["SKILL.md"])
        self.assertNotIn("Workspace Location Check", pin["SKILL.md"])
        self.assertIn(pin["commands/finalize.md"], bench.instructions(pin, CASES["F1"]))
        self.assertNotIn(pin["commands/finalize.md"], bench.instructions(pin, CASES["Q1"]))
        self.assertNotIn("SpecPowers", bench.instructions(bench.load_policy("base"), CASES["Q1"]))

    def test_v2_isolated_from_v1_commands(self):
        folder = ROOT.parent.parent / "skills" / "specpowers-v2"
        candidate = bench.load_policy("v2", folder)
        self.assertEqual(candidate, {"SKILL.md": (folder / "SKILL.md").read_text(encoding="utf-8")})
        baseline = bench.load_policy("v1")
        self.assertNotEqual(candidate["SKILL.md"], baseline["SKILL.md"])
        for key, case in CASES.items():
            with self.subTest(case=key):
                prompt = bench.instructions(candidate, case)
                self.assertIn(candidate["SKILL.md"], prompt)
                for original in baseline.values():
                    self.assertNotIn(original, prompt)

    def test_pairing_and_regrading(self):
        a = row("V1", "verify blocked")
        b = row("V1", "verify tdd verify done", "v1")
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            bench.report([a, b])
        self.assertIn("V1#1", stream.getvalue())
        for rows in ([a, a], [a, dict(b, model="different")], [dict(a, suite="old")],
                     [a, dict(b, repeat=2)], [dict(a, **{"pass": True})]):
            with self.assertRaises(ValueError):
                bench.report(rows)

    def test_mock_response_only(self):
        data = {"status": "completed", "model": "fake", "usage": {"total_tokens": 7},
                "output": [{"type": "message", "content": [{"type": "output_text", "text": "ask"}]}]}
        with patch.dict("os.environ", OPENAI_API_KEY="fake"), patch("urllib.request.urlopen") as mock:
            mock.return_value.__enter__.return_value = io.StringIO(json.dumps(data))
            self.assertEqual(bench.choose("test", "fake"), ("ask", 7, "fake"))
            request = json.loads(mock.call_args.args[0].data)
            self.assertFalse(request["store"])
            self.assertNotIn("tools", request)


if __name__ == "__main__":
    unittest.main()
