"""Exercise the pilot offline, including a pause in the middle of a triplet."""
import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import codex_pilot


def answer(prompt, model, effort):
    history = json.loads(prompt.split("已观察的动作和返回值\n")[-1].split("\n下一步动作")[0])
    return dict(answer=["tdd", "verify", "done"][len(history)], usage={}, elapsed=0)


class Pilot(unittest.TestCase):
    def test_pause_resume_and_replay(self):
        original = subprocess.check_output

        def output(cmd, **kw):
            return "fake" if cmd[0] == "codex" else original(cmd, **kw)

        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(io.StringIO()), \
                patch("codex_round.infer", side_effect=answer) as infer, \
                patch("subprocess.check_output", side_effect=output):
            root = Path(directory)

            def run(*args):
                with patch("sys.argv", ["pilot", directory, "--cases", "Q1", *args]):
                    codex_pilot.main()

            run()
            self.assertFalse(list(root.iterdir()))
            run("--live", "--max-calls", "4")
            self.assertEqual(infer.call_count, 4)
            self.assertFalse((root / "round.jsonl").exists())
            run()
            self.assertEqual(infer.call_count, 4)
            with self.assertRaises(ValueError):
                run("--live", "--max-calls", "5", "--effort", "changed")
            run("--live", "--max-calls", "5")
            rows = list(map(json.loads, (root / "round.jsonl").read_text().splitlines()))
            self.assertEqual({r["arm"] for r in rows}, {"base", "v1", "v2"})
            self.assertTrue(all(r["pass"] for r in rows))
            run()
            self.assertEqual(infer.call_count, 9)

    def test_failed_request_also_counts(self):
        def fail():
            raise RuntimeError

        request = codex_pilot.budgeted(fail, 1)
        with self.assertRaises(RuntimeError):
            request()
        with self.assertRaises(codex_pilot.Paused):
            request()
