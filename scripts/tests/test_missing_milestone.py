"""Check that a valid reward without a reached milestone contributes zero.

All fixtures are public-format synthetic metadata, not gated task submissions.
"""
import argparse
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "leaderboard_points.py"
spec = importlib.util.spec_from_file_location("leaderboard_points", SCRIPT)
leaderboard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(leaderboard)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


class MissingMilestoneTests(unittest.TestCase):
    def test_valid_reward_without_milestone_is_zero(self):
        for value in (None, -1, -1.0, 5, 2.9, True, "2", float("nan"), float("inf")):
            with self.subTest(milestone=value):
                self.assertEqual(
                    leaderboard.from_reward({"valid": 1, "milestone": value, "reward": 20}),
                    (0.0, None),
                )
        self.assertEqual(leaderboard.from_reward({"valid": 1, "reward": 20}), (0.0, None))

    def test_recognized_integer_milestones_keep_verifier_points(self):
        for m, p in enumerate((10, 15, 20, 50, 100)):
            for value in (m, float(m)):
                with self.subTest(milestone=value):
                    self.assertEqual(
                        leaderboard.from_reward({"valid": 1, "milestone": value, "reward": p}),
                        (float(p), f"L{m}"),
                    )

    def test_invalid_reward_is_zero_even_if_milestone_is_present(self):
        self.assertEqual(
            leaderboard.from_reward({"valid": 0, "milestone": 2, "reward": 20}),
            (0.0, "invalid"),
        )

    def test_direct_reward_collection_counts_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "kissing-numbers" / "reward.json"
            write_json(path, {"valid": 1, "milestone": -1, "reward": 20})
            args = argparse.Namespace(paths=[str(path)], task=None, label="example", site_runs=None, round="last")
            runs, skipped = leaderboard.collect(args, {"kissing-numbers"})
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0][3], 0)
            self.assertEqual(skipped, [])

    def test_completed_report_and_reward_fallback_count_zero(self):
        for source in ("report", "reward"):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                task = Path(tmp) / "run-1" / "kissing-numbers"
                write_json(task / "final_result.json", {"status": "completed", "best_round": "agent-1", "model": "example"})
                metrics = {"valid": 1, "reward": 20, "milestone": -1}
                if source == "report":
                    write_json(task / "submissions/agent-1/report.json", {"status": "completed", "submitted_at": 1, "metrics": metrics})
                else:
                    write_json(task / "verifier/agent-1/reward.json", metrics)
                for which in ("best", "last"):
                    args = argparse.Namespace(paths=[str(task)], task=None, label=None, site_runs=None, round=which)
                    runs, skipped = leaderboard.collect(args, {"kissing-numbers"})
                    self.assertEqual(len(runs), 1)
                    self.assertEqual(runs[0][3], 0)
                    self.assertEqual(skipped, [])


if __name__ == "__main__":
    unittest.main()
