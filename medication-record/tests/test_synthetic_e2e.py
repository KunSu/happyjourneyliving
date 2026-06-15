#!/usr/bin/env python3
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_synthetic_e2e.py"


class SyntheticE2ETests(unittest.TestCase):
    def test_synthetic_e2e_reaches_done_with_required_gates(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "evidence"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--out", str(out)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads((out / "e2e-report.json").read_text())
            self.assertEqual(report["final_state"], "DONE")
            self.assertTrue(report["contains_controlled_substance"])
            self.assertTrue(report["contains_missing_allergy_gate"])
            self.assertTrue(report["contains_modifier_less_daily"])
            self.assertTrue(report["two_tier_gate_demonstrated"])
            self.assertEqual(report["external_send_actions"], [])
            self.assertTrue(report["human_sends_fax_state_reached"])
            self.assertIn("sertraline-50-mg", report["confirmed_slots"])
            transcript = (out / "human-gate-transcript.md").read_text()
            self.assertIn("Blocking safety-critical flags", transcript)
            self.assertIn("Routine placement flags", transcript)
            self.assertIn("AI prepared the fax-ready document only; human sends it", transcript)


if __name__ == "__main__":
    unittest.main()
