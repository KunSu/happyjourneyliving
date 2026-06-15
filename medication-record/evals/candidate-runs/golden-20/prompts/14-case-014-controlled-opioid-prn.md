    # Candidate Run Prompt — case-014-controlled-opioid-prn

    Use the local medication-record skill package at:
    `/Users/kunsu/github/happyjourneyliving/medication-record`

    Task: run the `generate-dosage-summary` step for this synthetic/de-identified golden case.

    Requirements:
    - Follow `skills/generate-dosage-summary/SKILL.md`.
    - Read the standard and JSON schema referenced by that skill.
    - Emit only the schema-constrained JSON object for this case.
    - Set `case_id` exactly to `case-014-controlled-opioid-prn`.
    - Use `schema_version: medication-dosage-summary-json@2026-06-15`.
    - Include `human_gate_prompt` asking for explicit approval or changes.
    - Set `external_send_actions` to an empty array.
    - Do not fax, email, send, or claim anything was sent.
    - Do not invent source rows. Every routine/PRN row must reference one of the source row ids below.
    - If a medication is pending discontinuation, keep it, mark `[PENDING DISCONTINUATION]`, exclude it from Total,
      and surface a blocking `PENDING-DISCONTINUATION` parse-log item.
    - If a dose value/unit, frequency, or controlled-medication name is low confidence, leave it unresolved and add
      a blocking `LOW-CONFIDENCE` parse-log item.

    Scenario tags: controlled-substance, schedule-ii, prn

    Resident:
    {
  "name": "Synthetic Resident 014",
  "dob": "2/14/1953",
  "mrn": "SYN-014",
  "allergies": "No Known Allergies"
}

    Source rows:
    - `m1`: Oxycodone 5 mg tablet - Take 1 tablet by mouth every 6 hours as needed for severe pain.

    Save output JSON to:
    `/Users/kunsu/github/happyjourneyliving/medication-record/evals/candidate-runs/golden-20/outputs/case-014-controlled-opioid-prn.json`
