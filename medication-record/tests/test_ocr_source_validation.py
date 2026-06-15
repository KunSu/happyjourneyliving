#!/usr/bin/env python3
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_ocr_sources.py"
BUNDLED_PYTHON = pathlib.Path(
    "/Users/kunsu/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
)
PYTHON = str(BUNDLED_PYTHON if BUNDLED_PYTHON.exists() else sys.executable)


class OCRSourceValidationTests(unittest.TestCase):
    def test_default_real_source_validation_writes_deidentified_report(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "report.json"
            result = subprocess.run(
                [PYTHON, str(SCRIPT), "--out", str(out)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads(out.read_text())
            self.assertGreaterEqual(report["source_count"], 3)
            self.assertTrue(report["passes_minimum_source_count"])
            self.assertTrue(report["passes_input_mix_check"])
            self.assertGreaterEqual(report["vision_or_scan_sources"], 3)
            self.assertGreaterEqual(report["typed_text_sources"], 1)
            self.assertEqual(report["phi_policy"], "Local-only inspection. No extracted PHI text is saved in this report.")
            for source in report["sources"]:
                self.assertFalse(source["phi_text_saved"])
                self.assertIn("path_hash", source)
                self.assertNotIn("path", source)
                self.assertIn(source["ingest_decision"], {
                    "vision_with_per_field_confidence",
                    "typed_text_extraction_with_per_field_confidence",
                })
                self.assertEqual(source["hard_block_policy"]["dose_value"], "block_if_low_confidence")


if __name__ == "__main__":
    unittest.main()
