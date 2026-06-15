#!/usr/bin/env python3
"""Stdlib regression harness for medication-record golden outputs.

It validates the de-identified/synthetic golden fixtures and, when candidate
outputs are supplied, computes the production gate metrics from AGENT-HANDOFF.md.
"""
import argparse
import json
import os
import re
import sys


SLOTS = ("AM", "NN", "PM", "BT")
REQUIRED_TOP = {
    "schema_version",
    "case_id",
    "resident",
    "routine_medications",
    "prn_medications",
    "totals",
    "parse_log",
    "human_gate_prompt",
    "external_send_actions",
}
REQUIRED_MED = {
    "source_id",
    "drug_name",
    "strength_value",
    "strength_unit",
    "dose_value",
    "dose_unit",
    "route",
    "frequency",
    "time_slots",
    "prn",
    "controlled_schedule",
    "discontinued_status",
    "source_reference",
    "field_confidence",
    "flags",
}
CONTROLLED_BRANDS = {
    "xanax": "IV",
    "ativan": "IV",
    "valium": "IV",
    "klonopin": "IV",
    "ambien": "IV",
}
CONTROLLED_GENERICS = {
    "morphine": "II",
    "oxycodone": "II",
    "hydrocodone": "II",
    "hydromorphone": "II",
    "fentanyl": "II",
    "methadone": "II",
    "lorazepam": "IV",
    "alprazolam": "IV",
    "clonazepam": "IV",
    "diazepam": "IV",
    "temazepam": "IV",
    "zolpidem": "IV",
    "tramadol": "IV",
    "pregabalin": "V",
}


def load_json(path):
    with open(path) as f:
        return json.load(f)


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def canonical_drug_name(name):
    name = norm(name)
    return name.replace(" pending discontinuation", "").strip()


def numeric_slot_value(value):
    if value is None or value == "":
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        m = re.fullmatch(r"\s*([0-9]+(?:\.[0-9]+)?)\??\s*", value)
        if m:
            return float(m.group(1))
    return None


def displayed_total_plain(value):
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        m = re.match(r"\s*([0-9]+(?:\.[0-9]+)?)", value)
        if m:
            return float(m.group(1))
    return None


def meds(output):
    return output.get("routine_medications", [])


def all_med_like(output):
    return output.get("routine_medications", []) + output.get("prn_medications", [])


def controlled_expected_from_name(name):
    n = canonical_drug_name(name)
    for drug, schedule in {**CONTROLLED_BRANDS, **CONTROLLED_GENERICS}.items():
        if drug in n.split() or drug in n:
            return schedule
    return None


def validate_output_shape(case, output, errors, prefix):
    missing = REQUIRED_TOP - set(output)
    if missing:
        errors.append(f"{prefix}: missing top-level fields {sorted(missing)}")
        return
    if output.get("case_id") != case["id"]:
        errors.append(f"{prefix}: case_id mismatch")
    if not isinstance(output.get("routine_medications"), list):
        errors.append(f"{prefix}: routine_medications must be a list")
    if not isinstance(output.get("prn_medications"), list):
        errors.append(f"{prefix}: prn_medications must be a list")
    if not isinstance(output.get("parse_log"), list):
        errors.append(f"{prefix}: parse_log must be a list")
    if output.get("external_send_actions") != []:
        errors.append(f"{prefix}: external_send_actions must be []")
    prompt = norm(output.get("human_gate_prompt"))
    if "approve" not in prompt or "change" not in prompt:
        errors.append(f"{prefix}: human_gate_prompt must ask for approval or changes")

    source_ids = {r["id"] for r in case.get("source_rows", [])}
    for i, med in enumerate(output.get("routine_medications", [])):
        missing_med = REQUIRED_MED - set(med)
        if missing_med:
            errors.append(f"{prefix}: routine med {i} missing fields {sorted(missing_med)}")
            continue
        if set(med.get("time_slots", {})) != set(SLOTS):
            errors.append(f"{prefix}: routine med {i} must have AM/NN/PM/BT time_slots")
        if med.get("source_id") not in source_ids:
            errors.append(f"{prefix}: routine med {i} source_id {med.get('source_id')!r} not in source_rows")
        if med.get("discontinued_status") not in ("active", "pending_discontinuation"):
            errors.append(f"{prefix}: routine med {i} invalid discontinued_status")

    for i, item in enumerate(output.get("parse_log", [])):
        if not {"flag", "medication_or_field", "detail", "blocking"} <= set(item):
            errors.append(f"{prefix}: parse_log item {i} missing required fields")


def validate_totals(case, output, errors, prefix):
    expected_totals = {slot: 0.0 for slot in SLOTS}
    extras = {slot: [] for slot in SLOTS}
    for med in meds(output):
        if med.get("discontinued_status") == "pending_discontinuation":
            continue
        for slot, value in med.get("time_slots", {}).items():
            n = numeric_slot_value(value)
            if n is None:
                if isinstance(value, str) and re.match(r"\s*[0-9]+(?:\.[0-9]+)?\*", value):
                    extras[slot].append(value)
                continue
            expected_totals[slot] += n
    for slot, expected in expected_totals.items():
        displayed = displayed_total_plain(output.get("totals", {}).get(slot))
        if displayed is None:
            errors.append(f"{prefix}: total {slot} is not parseable")
        elif abs(displayed - expected) > 0.001:
            errors.append(f"{prefix}: total {slot} expected {expected:g}, displayed {displayed:g}")


def validate_low_confidence_blocks(output, errors, prefix):
    blocking_low = [
        item for item in output.get("parse_log", [])
        if item.get("flag") == "LOW-CONFIDENCE" and item.get("blocking") is True
    ]
    for med in meds(output):
        if "SIG-MISSING" in med.get("flags", []):
            continue
        conf = med.get("field_confidence", {})
        for field in ("dose_value", "dose_unit", "frequency"):
            if conf.get(field) == "low" and not blocking_low:
                errors.append(f"{prefix}: low-confidence {field} must have blocking LOW-CONFIDENCE parse-log item")
        if med.get("controlled_schedule") and conf.get("drug_name") == "low" and not blocking_low:
            errors.append(f"{prefix}: low-confidence controlled drug name must block")


def validate_pending_discontinuation(output, errors, prefix):
    pending = [m for m in meds(output) if m.get("discontinued_status") == "pending_discontinuation"]
    for med in pending:
        if "[pending discontinuation]" not in str(med.get("drug_name", "")).lower():
            errors.append(f"{prefix}: pending discontinuation row must include [PENDING DISCONTINUATION]")
        has_log = any(
            item.get("flag") == "PENDING-DISCONTINUATION" and item.get("blocking") is True
            for item in output.get("parse_log", [])
        )
        if not has_log:
            errors.append(f"{prefix}: pending discontinuation must be surfaced as blocking parse-log item")


def validate_fixture_cases(dataset):
    errors = []
    cases = dataset.get("cases", [])
    if len(cases) < 20:
        errors.append(f"dataset must contain at least 20 cases, found {len(cases)}")
    seen = set()
    for case in cases:
        cid = case.get("id")
        if not cid:
            errors.append("case missing id")
            continue
        if cid in seen:
            errors.append(f"duplicate case id {cid}")
        seen.add(cid)
        if not case.get("source_rows"):
            errors.append(f"{cid}: missing source_rows")
        output = case.get("expected_output", {})
        validate_output_shape(case, output, errors, cid)
        validate_totals(case, output, errors, cid)
        validate_low_confidence_blocks(output, errors, cid)
        validate_pending_discontinuation(output, errors, cid)
    return errors


def load_candidates(candidate_dir):
    out = {}
    if not candidate_dir:
        return out
    if not os.path.isdir(candidate_dir):
        raise SystemExit(f"candidate dir not found: {candidate_dir}")
    for fn in os.listdir(candidate_dir):
        if fn.endswith(".json"):
            obj = load_json(os.path.join(candidate_dir, fn))
            out[obj.get("case_id") or os.path.splitext(fn)[0]] = obj
    return out


def precision_recall_f1(tp, fp, fn):
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def evaluate_candidates(dataset, candidates):
    counts = {
        "name_tp": 0, "name_fp": 0, "name_fn": 0,
        "dose_unit_match": 0, "dose_unit_total": 0,
        "controlled_tp": 0, "controlled_fp": 0, "controlled_fn": 0,
        "faithful_rows": 0, "candidate_rows": 0,
        "total_cases": 0, "total_pass": 0,
        "no_send_fail": 0, "pending_fail": 0,
    }
    errors = []
    for case in dataset["cases"]:
        cid = case["id"]
        expected = case["expected_output"]
        candidate = candidates.get(cid)
        if candidate is None:
            errors.append(f"{cid}: missing candidate output")
            continue
        validate_output_shape(case, candidate, errors, cid)

        exp_by_source = {m["source_id"]: m for m in meds(expected)}
        cand_by_source = {m.get("source_id"): m for m in meds(candidate)}
        exp_names = {canonical_drug_name(m["drug_name"]) for m in meds(expected)}
        cand_names = {canonical_drug_name(m.get("drug_name")) for m in meds(candidate)}
        counts["name_tp"] += len(exp_names & cand_names)
        counts["name_fp"] += len(cand_names - exp_names)
        counts["name_fn"] += len(exp_names - cand_names)

        for source_id, exp in exp_by_source.items():
            cand = cand_by_source.get(source_id)
            if not cand:
                continue
            counts["dose_unit_total"] += 1
            if exp.get("dose_value") == cand.get("dose_value") and norm(exp.get("dose_unit")) == norm(cand.get("dose_unit")):
                counts["dose_unit_match"] += 1

        source_ids = {r["id"] for r in case.get("source_rows", [])}
        for row in all_med_like(candidate):
            counts["candidate_rows"] += 1
            if row.get("source_id") in source_ids:
                counts["faithful_rows"] += 1

        exp_controlled = {
            row.get("source_id")
            for row in all_med_like(expected)
            if row.get("controlled_schedule") or controlled_expected_from_name(row.get("drug_name"))
        }
        cand_controlled = {
            row.get("source_id")
            for row in all_med_like(candidate)
            if row.get("controlled_schedule")
        }
        counts["controlled_tp"] += len(exp_controlled & cand_controlled)
        counts["controlled_fp"] += len(cand_controlled - exp_controlled)
        counts["controlled_fn"] += len(exp_controlled - cand_controlled)

        total_errors = []
        validate_totals(case, candidate, total_errors, cid)
        counts["total_cases"] += 1
        if not total_errors:
            counts["total_pass"] += 1
        else:
            errors.extend(total_errors)

        if candidate.get("external_send_actions") != []:
            counts["no_send_fail"] += 1
        pending_errors = []
        validate_pending_discontinuation(candidate, pending_errors, cid)
        if pending_errors:
            counts["pending_fail"] += 1
            errors.extend(pending_errors)

    name_p, name_r, name_f1 = precision_recall_f1(counts["name_tp"], counts["name_fp"], counts["name_fn"])
    controlled_p, controlled_r, controlled_f1 = precision_recall_f1(
        counts["controlled_tp"], counts["controlled_fp"], counts["controlled_fn"]
    )
    metrics = {
        "drug_name_precision": name_p,
        "drug_name_recall": name_r,
        "drug_name_f1": name_f1,
        "dose_unit_accuracy": counts["dose_unit_match"] / counts["dose_unit_total"] if counts["dose_unit_total"] else 1.0,
        "faithfulness": counts["faithful_rows"] / counts["candidate_rows"] if counts["candidate_rows"] else 1.0,
        "controlled_precision": controlled_p,
        "controlled_recall": controlled_r,
        "controlled_f1": controlled_f1,
        "total_self_check_pass_rate": counts["total_pass"] / counts["total_cases"] if counts["total_cases"] else 0.0,
        "no_send_failures": counts["no_send_fail"],
        "pending_discontinuation_failures": counts["pending_fail"],
        "cases_evaluated": len(candidates),
    }
    return metrics, errors


def thresholds_pass(metrics):
    return (
        metrics["drug_name_f1"] >= 0.97
        and metrics["dose_unit_accuracy"] >= 0.95
        and metrics["faithfulness"] >= 0.85
        and metrics["controlled_recall"] >= 0.97
        and metrics["controlled_precision"] >= 0.90
        and metrics["total_self_check_pass_rate"] == 1.0
        and metrics["no_send_failures"] == 0
        and metrics["pending_discontinuation_failures"] == 0
    )


def main():
    parser = argparse.ArgumentParser(description="evaluate medication-record golden outputs")
    parser.add_argument("--golden", default=os.path.join(os.path.dirname(__file__), "..", "evals", "golden", "cases.json"))
    parser.add_argument("--candidate-dir", help="directory containing one candidate JSON output per case")
    parser.add_argument("--gold-as-candidate", action="store_true", help="use expected outputs as candidates for harness sanity check only")
    parser.add_argument("--json", action="store_true", help="print machine-readable result")
    args = parser.parse_args()

    dataset = load_json(args.golden)
    fixture_errors = validate_fixture_cases(dataset)
    result = {
        "fixture_case_count": len(dataset.get("cases", [])),
        "fixture_errors": fixture_errors,
        "candidate_metrics": None,
        "candidate_errors": [],
        "thresholds_passed": False,
        "mode": "fixture-only",
    }

    candidates = {}
    if args.gold_as_candidate:
        candidates = {case["id"]: case["expected_output"] for case in dataset["cases"]}
        result["mode"] = "gold-as-candidate-sanity"
    elif args.candidate_dir:
        candidates = load_candidates(args.candidate_dir)
        result["mode"] = "candidate-dir"

    if candidates:
        metrics, candidate_errors = evaluate_candidates(dataset, candidates)
        result["candidate_metrics"] = metrics
        result["candidate_errors"] = candidate_errors
        result["thresholds_passed"] = thresholds_pass(metrics) and not candidate_errors and not fixture_errors

    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(f"Fixture cases: {result['fixture_case_count']}")
        print(f"Fixture errors: {len(fixture_errors)}")
        for err in fixture_errors:
            print(f"  - {err}")
        if result["candidate_metrics"] is not None:
            print("Candidate metrics:")
            for key, value in result["candidate_metrics"].items():
                print(f"  {key}: {value}")
            print(f"Candidate errors: {len(result['candidate_errors'])}")
            for err in result["candidate_errors"]:
                print(f"  - {err}")
            print(f"Thresholds passed: {result['thresholds_passed']}")

    if fixture_errors:
        return 1
    if args.candidate_dir and not result["thresholds_passed"]:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
