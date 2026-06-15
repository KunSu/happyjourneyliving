#!/usr/bin/env python3
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "medrec.py"


class MedrecGuardTests(unittest.TestCase):
    def run_medrec(self, data_dir, *args, check=True):
        cmd = [sys.executable, str(SCRIPT), "--data-dir", str(data_dir), *args]
        result = subprocess.run(cmd, text=True, capture_output=True, check=False)
        if check and result.returncode != 0:
            self.fail(f"command failed: {' '.join(cmd)}\nstdout={result.stdout}\nstderr={result.stderr}")
        return result

    def advance_to_summary_verified(self, data_dir, resident):
        for state in ("INGESTED", "SUMMARY_DRAFT", "SUMMARY_VERIFIED"):
            self.run_medrec(data_dir, "state", "set", "--resident", resident, "--to", state)

    def add_audit(self, data_dir, resident, gate, decision="approved"):
        return self.run_medrec(
            data_dir,
            "audit",
            "add",
            "--resident",
            resident,
            "--gate",
            gate,
            "--approver",
            "Care Staff",
            "--item",
            f"{gate} item",
            "--decision",
            decision,
            "--model-version",
            "test-model",
            "--skill-version",
            "medication-record@test",
        )

    def test_forward_only_state_dag_rejects_illegal_jump(self):
        with tempfile.TemporaryDirectory() as td:
            data_dir = pathlib.Path(td)
            self.run_medrec(data_dir, "state", "set", "--resident", "Test Resident", "--to", "SUMMARY_DRAFT")
            result = self.run_medrec(
                data_dir,
                "state",
                "set",
                "--resident",
                "Test Resident",
                "--to",
                "FAXDOC_APPROVED",
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("invalid transition", result.stderr)

    def test_summary_approval_requires_approved_audit(self):
        with tempfile.TemporaryDirectory() as td:
            data_dir = pathlib.Path(td)
            resident = "Summary Gate"
            self.advance_to_summary_verified(data_dir, resident)
            result = self.run_medrec(
                data_dir, "state", "set", "--resident", resident, "--to", "SUMMARY_APPROVED", check=False
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("no approved 'summary_approval' audit", result.stderr)
            self.add_audit(data_dir, resident, "summary_approval")
            ok = self.run_medrec(data_dir, "state", "set", "--resident", resident, "--to", "SUMMARY_APPROVED")
            self.assertEqual(json.loads(ok.stdout)["state"], "SUMMARY_APPROVED")

    def test_faxdoc_approval_requires_approved_audit(self):
        with tempfile.TemporaryDirectory() as td:
            data_dir = pathlib.Path(td)
            resident = "Fax Gate"
            self.advance_to_summary_verified(data_dir, resident)
            self.add_audit(data_dir, resident, "summary_approval")
            for state in ("SUMMARY_APPROVED", "FAXDOC_DRAFT", "FAXDOC_VERIFIED"):
                self.run_medrec(data_dir, "state", "set", "--resident", resident, "--to", state)
            result = self.run_medrec(
                data_dir, "state", "set", "--resident", resident, "--to", "FAXDOC_APPROVED", check=False
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("no approved 'faxdoc_approval' audit", result.stderr)
            self.add_audit(data_dir, resident, "faxdoc_approval")
            ok = self.run_medrec(data_dir, "state", "set", "--resident", resident, "--to", "FAXDOC_APPROVED")
            self.assertEqual(json.loads(ok.stdout)["state"], "FAXDOC_APPROVED")

    def test_controlled_review_requires_second_review_audit(self):
        with tempfile.TemporaryDirectory() as td:
            data_dir = pathlib.Path(td)
            resident = "Controlled Gate"
            self.advance_to_summary_verified(data_dir, resident)
            self.run_medrec(data_dir, "state", "set", "--resident", resident, "--to", "CONTROLLED_SECOND_REVIEW")
            self.add_audit(data_dir, resident, "summary_approval")
            result = self.run_medrec(
                data_dir, "state", "set", "--resident", resident, "--to", "SUMMARY_APPROVED", check=False
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("controlled-substance second review is required", result.stderr)
            self.add_audit(data_dir, resident, "controlled_second_review")
            ok = self.run_medrec(data_dir, "state", "set", "--resident", resident, "--to", "SUMMARY_APPROVED")
            self.assertEqual(json.loads(ok.stdout)["state"], "SUMMARY_APPROVED")

    def test_audit_records_version_fields(self):
        with tempfile.TemporaryDirectory() as td:
            data_dir = pathlib.Path(td)
            self.add_audit(data_dir, "Versioned Audit", "summary_approval")
            listed = self.run_medrec(data_dir, "audit", "list", "--resident", "Versioned Audit")
            audit = json.loads(listed.stdout)[0]
            self.assertEqual(audit["approver"], "Care Staff")
            self.assertEqual(audit["model_version"], "test-model")
            self.assertEqual(audit["skill_version"], "medication-record@test")
            self.assertTrue(audit["date"])

    def test_force_recovery_is_logged(self):
        with tempfile.TemporaryDirectory() as td:
            data_dir = pathlib.Path(td)
            self.run_medrec(
                data_dir,
                "state",
                "set",
                "--resident",
                "Forced State",
                "--to",
                "DONE",
                "--force",
                "--note",
                "manual recovery",
            )
            state = self.run_medrec(data_dir, "state", "get", "--resident", "Forced State")
            history = json.loads(state.stdout)["history"]
            self.assertIn("[FORCED] manual recovery", history[-1]["note"])

    def test_confirmed_slot_memory_round_trip(self):
        with tempfile.TemporaryDirectory() as td:
            data_dir = pathlib.Path(td)
            self.run_medrec(
                data_dir,
                "graph",
                "confirm-slot",
                "--resident",
                "Slot Memory",
                "--medication",
                "Sertraline 50 mg",
                "--slot",
                "AM",
                "--confirmed-by",
                "Care Staff",
                "--source-sig",
                "take 1 tablet daily",
            )
            slots = self.run_medrec(data_dir, "graph", "confirmed-slots", "--resident", "Slot Memory")
            data = json.loads(slots.stdout)
            self.assertIn("sertraline-50-mg", data)
            self.assertEqual(data["sertraline-50-mg"]["slot"], "AM")
            self.assertEqual(data["sertraline-50-mg"]["confirmed_by"], "Care Staff")

    def test_skill_docs_preserve_no_send_and_no_auto_delete_guards(self):
        human_gate = (ROOT / "skills" / "human-gate" / "SKILL.md").read_text()
        generate = (ROOT / "skills" / "generate-dosage-summary" / "SKILL.md").read_text()
        standard = (
            ROOT / "assets" / "medication-dosage-summary" / "Medication-Dosage-Summary-Standard.md"
        ).read_text()
        self.assertIn("Approve as-is, or tell me what to change?", human_gate)
        self.assertIn("human", human_gate.lower())
        self.assertIn("faxes", human_gate.lower())
        self.assertIn("Never delete a row automatically", generate)
        self.assertIn("[PENDING DISCONTINUATION]", standard)
        self.assertIn("exclude it from the Total", standard)


if __name__ == "__main__":
    unittest.main()
