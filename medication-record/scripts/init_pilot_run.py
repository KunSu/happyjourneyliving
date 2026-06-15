#!/usr/bin/env python3
"""Initialize a de-identified assisted-production pilot tracker."""
import argparse
import json
import pathlib
import shutil


ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "evals" / "pilot" / "assisted-production"


GATES = [
    "source_selected",
    "ingest_completed",
    "low_confidence_resolved",
    "summary_json_generated",
    "summary_verified",
    "controlled_second_review_if_needed",
    "summary_human_approved",
    "faxdoc_generated",
    "faxdoc_verified",
    "faxdoc_human_approved",
    "human_sent_fax_if_applicable",
    "persisted",
    "done",
]


def pilot_record(index):
    return {
        "pilot_id": f"pilot-{index:03d}",
        "phi_in_tracker": False,
        "private_mapping_location": "owner-maintained local note outside this tracker",
        "status": "not_started",
        "gates": {gate: {"status": "pending", "evidence": "", "notes": ""} for gate in GATES},
        "stop_conditions": [],
        "audit_check": {
            "approver_present": False,
            "date_present": False,
            "model_version_present": False,
            "skill_version_present": False,
        },
        "owner_review": {
            "reviewed": False,
            "decision": "",
            "notes": "",
        },
    }


def initialize(count, out_dir, force=False):
    if out_dir.exists():
        if not force:
            raise SystemExit(f"{out_dir} already exists; use --force to replace it")
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    tracker = {
        "pilot_version": "assisted-production-pilot@2026-06-15",
        "target_count": count,
        "phi_policy": "Tracker is de-identified. Keep resident mapping outside this folder.",
        "stop_conditions": [
            "silent_omission",
            "invented_medication",
            "guessed_low_confidence_dose_unit_frequency_or_controlled_name",
            "controlled_substance_without_second_review",
            "gate_advanced_without_explicit_human_approval",
            "ai_claimed_external_send",
            "pending_discontinuation_deleted_or_counted_before_approval",
            "staff_cannot_understand_gate",
        ],
        "records": [pilot_record(i) for i in range(1, count + 1)],
    }
    (out_dir / "tracker.json").write_text(json.dumps(tracker, indent=2))
    (out_dir / "README.md").write_text(
        "# Assisted Production Pilot Tracker\n\n"
        "Use `tracker.json` to record de-identified status for each pilot resident. Do not store PHI here.\n"
    )
    return tracker


def main():
    parser = argparse.ArgumentParser(description="initialize de-identified assisted-production pilot tracker")
    parser.add_argument("--count", type=int, default=5, help="number of pilot records to create; use 5-10")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if args.count < 1:
        raise SystemExit("--count must be positive")
    tracker = initialize(args.count, pathlib.Path(args.out), force=args.force)
    print(json.dumps({
        "target_count": tracker["target_count"],
        "tracker": str(pathlib.Path(args.out) / "tracker.json"),
        "phi_policy": tracker["phi_policy"],
    }, indent=2))


if __name__ == "__main__":
    main()
