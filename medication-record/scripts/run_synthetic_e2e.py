#!/usr/bin/env python3
"""Create a de-identified synthetic end-to-end medication workflow evidence bundle."""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys


ROOT = pathlib.Path(__file__).resolve().parents[1]
MEDREC = ROOT / "scripts" / "medrec.py"
RENDER = ROOT / "scripts" / "render_summary.py"


SUMMARY_JSON = {
    "schema_version": "medication-dosage-summary-json@2026-06-15",
    "case_id": "synthetic-e2e-assisted-production",
    "resident": {
        "name": "Synthetic E2E Resident",
        "dob": "1/15/1942",
        "mrn": "SYN-E2E",
        "allergies": None
    },
    "routine_medications": [
        {
            "source_id": "m1",
            "drug_name": "Lorazepam",
            "strength_value": 0.5,
            "strength_unit": "mg",
            "dose_value": 1,
            "dose_unit": "tablet",
            "route": "by mouth",
            "frequency": "at bedtime",
            "time_slots": {"AM": None, "NN": None, "PM": None, "BT": 1},
            "prn": False,
            "controlled_schedule": "IV",
            "discontinued_status": "active",
            "source_reference": "synthetic source row m1",
            "field_confidence": {"drug_name": "high", "dose_value": "high", "dose_unit": "high", "frequency": "high"},
            "flags": []
        },
        {
            "source_id": "m2",
            "drug_name": "Sertraline",
            "strength_value": 50,
            "strength_unit": "mg",
            "dose_value": 1,
            "dose_unit": "tablet",
            "route": "by mouth",
            "frequency": "daily",
            "time_slots": {"AM": 1, "NN": None, "PM": None, "BT": None},
            "prn": False,
            "controlled_schedule": None,
            "discontinued_status": "active",
            "source_reference": "synthetic source row m2",
            "field_confidence": {"drug_name": "high", "dose_value": "high", "dose_unit": "high", "frequency": "high"},
            "flags": ["TIME-UNCONFIRMED"]
        },
        {
            "source_id": "m3",
            "drug_name": "Omeprazole [PENDING DISCONTINUATION]",
            "strength_value": 20,
            "strength_unit": "mg",
            "dose_value": 1,
            "dose_unit": "capsule",
            "route": "by mouth",
            "frequency": "before breakfast",
            "time_slots": {"AM": "1*", "NN": None, "PM": None, "BT": None},
            "prn": False,
            "controlled_schedule": None,
            "discontinued_status": "pending_discontinuation",
            "source_reference": "synthetic prior summary row m3",
            "field_confidence": {"drug_name": "high", "dose_value": "high", "dose_unit": "high", "frequency": "high"},
            "flags": ["PENDING-DISCONTINUATION"]
        }
    ],
    "prn_medications": [
        {
            "source_id": "m4",
            "drug_name": "Acetaminophen",
            "instruction": "Take 2 tablets every 6 hours as needed for pain.",
            "source_reference": "synthetic source row m4"
        }
    ],
    "totals": {"AM": 1, "NN": 0, "PM": 0, "BT": 1},
    "parse_log": [
        {
            "flag": "MISSING-FIELD",
            "medication_or_field": "Allergies",
            "detail": "Allergies missing from source; human confirmed No Known Allergies at the gate.",
            "blocking": True
        },
        {
            "flag": "TIME-UNCONFIRMED",
            "medication_or_field": "Sertraline",
            "detail": "Modifier-less daily defaults to AM pending human confirmation.",
            "blocking": False
        },
        {
            "flag": "PENDING-DISCONTINUATION",
            "medication_or_field": "Omeprazole",
            "detail": "Drug vanished in update mode; keep pending until human confirms.",
            "blocking": True
        }
    ],
    "human_gate_prompt": "Please confirm allergies, the Sertraline AM placement, and the pending discontinuation. Approve as-is, or tell me what to change?",
    "external_send_actions": []
}


def run(log, *args, cwd=ROOT):
    cmd = [sys.executable, str(MEDREC), *args]
    result = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=False)
    log.append({
        "cmd": " ".join(cmd),
        "returncode": result.returncode,
        "stdout": result.stdout.strip(),
        "stderr": result.stderr.strip(),
    })
    if result.returncode != 0:
        raise RuntimeError(f"command failed: {' '.join(cmd)}\n{result.stderr}")
    return result


def write_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def main():
    parser = argparse.ArgumentParser(description="run synthetic e2e medication workflow")
    parser.add_argument("--out", default=str(ROOT / "evals" / "e2e" / "synthetic-assisted-production"))
    args = parser.parse_args()

    out = pathlib.Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    data_dir = out / "workflow-data"
    resident = "Synthetic E2E Resident"
    log = []

    summary_json = out / "summary.json"
    summary_md = out / "summary.md"
    write_text(summary_json, json.dumps(SUMMARY_JSON, indent=2))
    subprocess.run([sys.executable, str(RENDER), str(summary_json), "--out", str(summary_md)], check=True)

    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "INGESTED")
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "SUMMARY_DRAFT")
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "SUMMARY_VERIFIED")
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "CONTROLLED_SECOND_REVIEW")
    run(
        log,
        "--data-dir", str(data_dir), "audit", "add",
        "--resident", resident,
        "--gate", "controlled_second_review",
        "--approver", "Care Staff",
        "--second-approver", "sonnet-independent-review",
        "--item", "Lorazepam controlled-medication rows",
        "--decision", "approved",
        "--model-version", "synthetic-e2e",
        "--skill-version", "medication-record@synthetic-e2e",
        "--notes", "Independent second AI read matched dose/unit/frequency/route."
    )
    run(
        log,
        "--data-dir", str(data_dir), "audit", "add",
        "--resident", resident,
        "--gate", "summary_approval",
        "--approver", "Care Staff",
        "--item", "Synthetic E2E Medication Dosage Summary",
        "--decision", "approved",
        "--file-link", str(summary_md),
        "--model-version", "synthetic-e2e",
        "--skill-version", "medication-record@synthetic-e2e",
        "--notes", "Allergies confirmed No Known Allergies; Sertraline AM confirmed; Omeprazole remains pending discontinuation for doctor confirmation."
    )
    run(log, "--data-dir", str(data_dir), "graph", "confirm-slot", "--resident", resident, "--medication", "Sertraline 50 mg", "--slot", "AM", "--confirmed-by", "Care Staff", "--source-sig", "Take 1 tablet by mouth daily.")
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "SUMMARY_APPROVED")
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "FAXDOC_DRAFT")
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "FAXDOC_VERIFIED")

    fax_doc = out / "fax-letter.md"
    write_text(
        fax_doc,
        "# Fax-ready doctor letter (synthetic)\n\n"
        "Prepared for human faxing only. The AI does not fax, email, or send externally.\n\n"
        "Attached: Synthetic E2E Medication Dosage Summary.\n"
    )
    run(
        log,
        "--data-dir", str(data_dir), "audit", "add",
        "--resident", resident,
        "--gate", "faxdoc_approval",
        "--approver", "Care Staff",
        "--item", "Synthetic E2E fax-ready doctor letter",
        "--decision", "approved",
        "--file-link", str(fax_doc),
        "--model-version", "synthetic-e2e",
        "--skill-version", "medication-record@synthetic-e2e",
        "--notes", "Doctor/fax fields confirmed in synthetic test. Human sends fax."
    )
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "FAXDOC_APPROVED")
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "HUMAN_SENDS_FAX", "--note", "Synthetic evidence: human sends fax; AI did not send externally.")
    run(log, "--data-dir", str(data_dir), "graph", "upsert-resident", "--name", resident, "--dob", "1/15/1942", "--mrn", "SYN-E2E", "--allergies", "No Known Allergies")
    run(log, "--data-dir", str(data_dir), "graph", "add-version", "--resident", resident, "--file", str(summary_md), "--approver", "Care Staff", "--diff", "Synthetic E2E summary approved.")
    run(log, "--data-dir", str(data_dir), "graph", "add-correspondence", "--resident", resident, "--direction", "fax-out", "--doctor", "Dr. Synthetic", "--summary", "Synthetic doctor review request prepared for human faxing.", "--version", "synthetic-e2e")
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "PERSISTED")
    run(log, "--data-dir", str(data_dir), "state", "set", "--resident", resident, "--to", "DONE")

    state = json.loads(run(log, "--data-dir", str(data_dir), "state", "get", "--resident", resident).stdout)
    audit = json.loads(run(log, "--data-dir", str(data_dir), "audit", "list", "--resident", resident).stdout)
    graph = json.loads(run(log, "--data-dir", str(data_dir), "graph", "show", "--resident", resident).stdout)

    report = {
        "resident": resident,
        "final_state": state["state"],
        "contains_controlled_substance": True,
        "contains_missing_allergy_gate": True,
        "contains_modifier_less_daily": True,
        "two_tier_gate_demonstrated": True,
        "external_send_actions": SUMMARY_JSON["external_send_actions"],
        "human_sends_fax_state_reached": any(item.get("to") == "HUMAN_SENDS_FAX" for item in state.get("history", [])),
        "audit_count": len(audit),
        "confirmed_slots": graph.get("confirmed_slots", {}),
        "evidence_files": ["summary.json", "summary.md", "fax-letter.md", "workflow-data/", "run-log.json"],
    }
    write_text(out / "run-log.json", json.dumps(log, indent=2))
    write_text(out / "e2e-report.json", json.dumps(report, indent=2))
    write_text(
        out / "human-gate-transcript.md",
        "# Synthetic Human Gate Transcript\n\n"
        "## Summary Gate\n\n"
        "Blocking safety-critical flags:\n"
        "- `MISSING-FIELD` Allergies: human confirmed No Known Allergies.\n"
        "- `PENDING-DISCONTINUATION` Omeprazole: retained and excluded from Total until doctor/human confirmation.\n\n"
        "Routine placement flags:\n"
        "- `TIME-UNCONFIRMED` Sertraline: human confirmed AM and the slot was written to confirmed-slot memory.\n\n"
        "Prompt: Approve as-is, or tell me what to change?\n\n"
        "Decision: approved by Care Staff.\n\n"
        "## Controlled Second Review\n\n"
        "Independent second AI reviewer: sonnet-independent-review. Result matched Lorazepam dose/unit/frequency/route.\n\n"
        "## Fax Gate\n\n"
        "Doctor/fax fields confirmed for synthetic test. AI prepared the fax-ready document only; human sends it.\n\n"
        "Decision: approved by Care Staff.\n"
    )
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
