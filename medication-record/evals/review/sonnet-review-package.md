# Sonnet / Owner Review Package — Medication Record Assisted Production

Date: 2026-06-15
Scope: local-only review package. Do not paste real PHI into external systems.

## Review Goal

Assess whether the medication-record skill package is ready for **Assisted Production**:
care-home staff may use AI-produced Medication Dosage Summary and fax-ready letter artifacts only after explicit
human review/approval.

This package is for a local Claude Sonnet review first. The owner will run a separate human gate after reviewing
the Sonnet feedback.

## Files To Review

- `AGENT-HANDOFF.md` — acceptance criteria, owner decisions, production gates.
- `SKILL.md` — orchestrator, state machine, resume flow, PHI/BAA/non-negotiables.
- `skills/*/SKILL.md` — sub-skill instructions, especially:
  - `ingest-full-med-list`
  - `generate-dosage-summary`
  - `verify-dosage-summary`
  - `controlled-substance-review`
  - `human-gate`
- `assets/medication-dosage-summary/Medication-Dosage-Summary-Standard.md`
- `assets/medication-dosage-summary/Medication-Dosage-Summary-Schema.json`
- `scripts/medrec.py`
- `scripts/eval_medrec.py`
- `scripts/render_summary.py`
- `scripts/run_synthetic_e2e.py`
- `scripts/validate_ocr_sources.py`
- `evals/golden/cases.json`
- `evals/e2e/synthetic-assisted-production/e2e-report.json`
- `evals/ocr/real-source-validation.json`
- `evals/STATUS.md`

## Current Automated Evidence

Run:

```bash
python3 -m unittest discover -s /Users/kunsu/github/happyjourneyliving/medication-record/tests
```

Expected: all tests pass.

Run:

```bash
python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/eval_medrec.py --gold-as-candidate --json
```

Expected: 20 fixture cases, 0 fixture errors, gold-as-candidate sanity thresholds pass.

Run:

```bash
/Users/kunsu/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  /Users/kunsu/github/happyjourneyliving/medication-record/scripts/validate_ocr_sources.py
```

Expected: de-identified report with at least 3 real scan/fax sources and at least 1 typed source, no PHI text saved.

## Rubric

Use this 4-level rubric for each section:

- **4 — Ready for assisted production:** evidence is strong; remaining work is explicitly human/compliance only.
- **3 — Ready for limited shadow/owner trial:** mostly sound, but one or more operational risks need owner awareness.
- **2 — Not ready:** important safety, workflow, or evaluation gap remains.
- **1 — Unsafe / block:** a non-negotiable is violated or a patient-safety failure can pass silently.

### 1. Safety Gates

Check:
- Human gates cannot be skipped in `medrec.py`.
- Controlled-substance path requires independent second AI review plus one human approval.
- AI never sends fax/email externally.
- Vanished or `(Discontinue)` medication is kept as `[PENDING DISCONTINUATION]`, excluded from Total, and surfaced.

Score:

Notes:

### 2. Ingest / OCR Safety

Check:
- Typed PDF/Word and scan/fax/photo paths are distinguished.
- Per-field confidence is required.
- Low confidence on dose value, dose unit, frequency, or controlled-medication name blocks until human confirmation.
- Real-source validation evidence is de-identified and local-only.

Score:

Notes:

### 3. Dosage Summary Output Contract

Check:
- `generate-dosage-summary` emits schema JSON as source of truth.
- Markdown is rendered from JSON, not manually maintained separately.
- Totals are mechanically recountable.
- Every output row traces to a source row.

Score:

Notes:

### 4. Human Gate Usability

Check:
- Safety-critical flags and routine `TIME-UNCONFIRMED` flags are separated.
- Care-home staff can understand what to approve, change, or confirm.
- Resume flow is clear for a paused workflow.
- Confirmed-slot memory prevents repeated monthly alert fatigue.

Score:

Notes:

### 5. Evaluation Coverage

Check:
- 20 synthetic/de-identified golden cases cover the expected risk scenarios.
- Regression harness measures drug-name F1, dose/unit accuracy, faithfulness, controlled flag precision/recall,
  Total self-check, no-send, and pending-discontinuation behavior.
- Synthetic E2E evidence reaches `DONE` through all required gates.

Score:

Notes:

### 6. Compliance / PHI Boundary

Check:
- BAA/HIPAA status is documented as human/compliance item.
- PHI remains local.
- Real source validation does not save PHI text.
- Disk encryption deferral and accepted local disk risk are documented.

Score:

Notes:

## Known Non-Human-Automated Gaps

These should not be faked:

- Anthropic BAA / HIPAA arrangement is being prepared; owner must mark signed/complete.
- Owner human gate after Sonnet review is still required.
- Real `generate-dosage-summary` candidate outputs have not yet been benchmarked across all 20 golden cases.
- Full field-level OCR/vision extraction on real scan/fax/photo sources still needs human-verified outputs.

## Review Decision

Choose one:

- [ ] Ready for owner-run assisted production trial.
- [ ] Ready only for shadow mode.
- [ ] Not ready; address blockers below.

Required blockers before assisted production:

1.
2.
3.

Reviewer:

Model / person:

Date:
