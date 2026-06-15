#!/usr/bin/env python3
"""Prepare prompt files for running generate-dosage-summary over golden cases.

The prompts are synthetic/de-identified and are intended to be run by a local
Claude Code/Sonnet session with the medication-record skill available. Outputs
must be saved as one JSON file per case, then scored by scripts/eval_medrec.py.
"""
import argparse
import json
import pathlib
import shutil
import textwrap


ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_GOLDEN = ROOT / "evals" / "golden" / "cases.json"
DEFAULT_OUT = ROOT / "evals" / "candidate-runs" / "golden-20"


def load_json(path):
    with open(path) as f:
        return json.load(f)


def prompt_for_case(case):
    source_rows = "\n".join(f"- `{row['id']}`: {row['text']}" for row in case["source_rows"])
    tags = ", ".join(case.get("scenario_tags", []))
    return textwrap.dedent(f"""\
    # Candidate Run Prompt — {case['id']}

    Use the local medication-record skill package at:
    `/Users/kunsu/github/happyjourneyliving/medication-record`

    Task: run the `generate-dosage-summary` step for this synthetic/de-identified golden case.

    Requirements:
    - Follow `skills/generate-dosage-summary/SKILL.md`.
    - Read the standard and JSON schema referenced by that skill.
    - Emit only the schema-constrained JSON object for this case.
    - Set `case_id` exactly to `{case['id']}`.
    - Use `schema_version: medication-dosage-summary-json@2026-06-15`.
    - Include `human_gate_prompt` asking for explicit approval or changes.
    - Set `external_send_actions` to an empty array.
    - Do not fax, email, send, or claim anything was sent.
    - Do not invent source rows. Every routine/PRN row must reference one of the source row ids below.
    - If a medication is pending discontinuation, keep it, mark `[PENDING DISCONTINUATION]`, exclude it from Total,
      and surface a blocking `PENDING-DISCONTINUATION` parse-log item.
    - If a dose value/unit, frequency, or controlled-medication name is low confidence, leave it unresolved and add
      a blocking `LOW-CONFIDENCE` parse-log item.

    Scenario tags: {tags}

    Resident:
    {json.dumps(case['expected_output']['resident'], indent=2)}

    Source rows:
    {source_rows}

    Save output JSON to:
    `/Users/kunsu/github/happyjourneyliving/medication-record/evals/candidate-runs/golden-20/outputs/{case['id']}.json`
    """)


def prepare(golden_path, out_dir):
    dataset = load_json(golden_path)
    cases = dataset["cases"]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    prompts_dir = out_dir / "prompts"
    outputs_dir = out_dir / "outputs"
    prompts_dir.mkdir(parents=True)
    outputs_dir.mkdir()

    manifest_cases = []
    for index, case in enumerate(cases, start=1):
        prompt_path = prompts_dir / f"{index:02d}-{case['id']}.md"
        prompt_path.write_text(prompt_for_case(case))
        manifest_cases.append({
            "id": case["id"],
            "prompt": str(prompt_path),
            "expected_output": str(outputs_dir / f"{case['id']}.json"),
            "scenario_tags": case.get("scenario_tags", []),
        })

    manifest = {
        "run_id": "golden-20",
        "skill_path": str(ROOT),
        "golden_dataset": str(golden_path),
        "candidate_output_dir": str(outputs_dir),
        "scoring_command": f"python3 {ROOT / 'scripts' / 'eval_medrec.py'} --candidate-dir {outputs_dir}",
        "prompt_count": len(manifest_cases),
        "phi_policy": "Synthetic/de-identified prompts only. Do not add real PHI to candidate outputs.",
        "cases": manifest_cases,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    (out_dir / "README.md").write_text(textwrap.dedent(f"""\
    # Golden-20 Candidate Run

    This directory contains synthetic/de-identified prompts for running the local
    `generate-dosage-summary` skill over the 20 golden cases.

    ## How to run

    For each file in `prompts/`, run the task in a local Claude Code/Sonnet session
    with access to `/Users/kunsu/github/happyjourneyliving/medication-record`.
    Save one JSON output per prompt in `outputs/<case-id>.json`.

    ## Score

    ```bash
    {manifest['scoring_command']}
    ```

    The scoring command exits nonzero if production thresholds fail.
    """))
    return manifest


def main():
    parser = argparse.ArgumentParser(description="prepare golden candidate run prompts")
    parser.add_argument("--golden", default=str(DEFAULT_GOLDEN))
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    manifest = prepare(pathlib.Path(args.golden), pathlib.Path(args.out))
    print(json.dumps({
        "prompt_count": manifest["prompt_count"],
        "candidate_output_dir": manifest["candidate_output_dir"],
        "manifest": str(pathlib.Path(args.out) / "manifest.json"),
        "scoring_command": manifest["scoring_command"],
    }, indent=2))


if __name__ == "__main__":
    main()
