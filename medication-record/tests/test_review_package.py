#!/usr/bin/env python3
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "evals" / "review" / "sonnet-review-package.md"


class ReviewPackageTests(unittest.TestCase):
    def test_review_package_exists_and_names_required_gates(self):
        text = PACKAGE.read_text()
        self.assertIn("Ready for assisted production", text)
        self.assertIn("Safety Gates", text)
        self.assertIn("Ingest / OCR Safety", text)
        self.assertIn("Dosage Summary Output Contract", text)
        self.assertIn("Human Gate Usability", text)
        self.assertIn("Compliance / PHI Boundary", text)
        self.assertIn("Known Non-Human-Automated Gaps", text)
        self.assertIn("Real `generate-dosage-summary` candidate outputs have not yet been benchmarked", text)


if __name__ == "__main__":
    unittest.main()
