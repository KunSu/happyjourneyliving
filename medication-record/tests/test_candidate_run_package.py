#!/usr/bin/env python3
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "prepare_candidate_run.py"


class CandidateRunPackageTests(unittest.TestCase):
    def test_prepare_candidate_run_creates_20_prompts_and_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td) / "candidate-run"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--out", str(out)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            manifest = json.loads((out / "manifest.json").read_text())
            self.assertEqual(manifest["prompt_count"], 20)
            self.assertEqual(len(manifest["cases"]), 20)
            self.assertTrue((out / "README.md").exists())
            self.assertTrue((out / "outputs").is_dir())
            prompts = sorted((out / "prompts").glob("*.md"))
            self.assertEqual(len(prompts), 20)
            first_prompt = prompts[0].read_text()
            self.assertIn("Use the local medication-record skill package", first_prompt)
            self.assertIn("external_send_actions", first_prompt)
            self.assertIn("Do not fax, email, send", first_prompt)
            self.assertIn("Save output JSON to:", first_prompt)
            self.assertIn("--candidate-dir", manifest["scoring_command"])


if __name__ == "__main__":
    unittest.main()
