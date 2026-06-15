#!/usr/bin/env python3
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "init_pilot_run.py"
RUNBOOK = ROOT / "evals" / "pilot" / "assisted-production-pilot-runbook.md"


class PilotPackageTests(unittest.TestCase):
    def test_pilot_runbook_covers_stop_conditions_and_phi_policy(self):
        text = RUNBOOK.read_text()
        self.assertIn("5-10 real residents", text)
        self.assertIn("Do not paste resident names, DOB, MRN", text)
        self.assertIn("Stop Conditions", text)
        self.assertIn("AI claims it faxed/emailed/sent externally", text)
        self.assertIn("Pilot Exit Criteria", text)

    def test_init_pilot_run_creates_deidentified_tracker(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "pilot"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--count", "5", "--out", str(out)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            tracker = json.loads((out / "tracker.json").read_text())
            self.assertEqual(tracker["target_count"], 5)
            self.assertIn("silent_omission", tracker["stop_conditions"])
            self.assertEqual(len(tracker["records"]), 5)
            first = tracker["records"][0]
            self.assertEqual(first["pilot_id"], "pilot-001")
            self.assertFalse(first["phi_in_tracker"])
            self.assertNotIn("resident_name", first)
            self.assertIn("summary_human_approved", first["gates"])
            self.assertIn("model_version_present", first["audit_check"])


if __name__ == "__main__":
    unittest.main()
