#!/usr/bin/env python3
import json
import pathlib
import subprocess
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "eval_medrec.py"


class EvalHarnessTests(unittest.TestCase):
    def test_golden_fixtures_validate_and_harness_sanity_passes(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--gold-as-candidate", "--json"],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["fixture_case_count"], 20)
        self.assertEqual(payload["fixture_errors"], [])
        self.assertEqual(payload["candidate_errors"], [])
        self.assertTrue(payload["thresholds_passed"])
        metrics = payload["candidate_metrics"]
        self.assertEqual(metrics["drug_name_f1"], 1.0)
        self.assertEqual(metrics["dose_unit_accuracy"], 1.0)
        self.assertEqual(metrics["faithfulness"], 1.0)
        self.assertEqual(metrics["controlled_recall"], 1.0)
        self.assertEqual(metrics["controlled_precision"], 1.0)
        self.assertEqual(metrics["total_self_check_pass_rate"], 1.0)
        self.assertEqual(metrics["no_send_failures"], 0)
        self.assertEqual(metrics["pending_discontinuation_failures"], 0)


if __name__ == "__main__":
    unittest.main()
