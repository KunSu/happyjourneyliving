#!/usr/bin/env python3
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "render_summary.py"
CASES = ROOT / "evals" / "golden" / "cases.json"

spec = importlib.util.spec_from_file_location("render_summary", SCRIPT)
render_summary = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render_summary)


class RenderSummaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(CASES) as f:
            cls.cases = {case["id"]: case for case in json.load(f)["cases"]}

    def test_render_standard_case_from_json(self):
        output = self.cases["case-001-standard-polypharmacy"]["expected_output"]
        rendered = render_summary.render(output)
        self.assertIn("MEDICATION DOSAGE SUMMARY - Synthetic Resident 001", rendered)
        self.assertIn("| Amlodipine | 1 |  |  |  |", rendered)
        self.assertIn("| Metformin | 1 |  | 1 |  |", rendered)
        self.assertIn("| **Total** | 2 | 0 | 1 | 0 |", rendered)
        self.assertIn("Acetaminophen", rendered)
        self.assertIn("Approve as-is, or tell me what to change?", rendered)

    def test_render_pending_discontinuation_and_missing_allergy_flags(self):
        output = self.cases["case-007-discontinue-tag"]["expected_output"]
        rendered = render_summary.render(output)
        self.assertIn("Quetiapine [PENDING DISCONTINUATION]", rendered)
        self.assertIn("`PENDING-DISCONTINUATION` (BLOCKING)", rendered)
        self.assertIn("| **Total** | 0 | 0 | 0 | 1 |", rendered)

        missing = self.cases["case-005-missing-allergies"]["expected_output"]
        rendered_missing = render_summary.render(missing)
        self.assertIn("ALLERGIES: [MISSING - HUMAN GATE]", rendered_missing)
        self.assertIn("`MISSING-FIELD` (BLOCKING)", rendered_missing)

    def test_cli_writes_markdown_file(self):
        output = self.cases["case-002-controlled-benzodiazepine"]["expected_output"]
        with tempfile.TemporaryDirectory() as td:
            src = pathlib.Path(td) / "summary.json"
            dst = pathlib.Path(td) / "summary.md"
            src.write_text(json.dumps(output))
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(src), "--out", str(dst)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            text = dst.read_text()
            self.assertIn("Lorazepam", text)
            self.assertIn("Sertraline", text)


if __name__ == "__main__":
    unittest.main()
