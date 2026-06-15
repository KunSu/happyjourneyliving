# Medication-Record Production Status

Date: 2026-06-15
Target: Assisted Production first. Owner will run 5-10 real residents before considering full CLI production.

Status legend:
- GREEN: implemented and backed by current evidence.
- YELLOW: partially implemented or documented, but production evidence is incomplete.
- RED: not implemented or no meaningful evidence yet.
- HUMAN: requires owner/compliance/clinical action.

## Current Evidence

Guard test command:

```bash
python3 -m unittest discover -s /Users/kunsu/github/happyjourneyliving/medication-record/tests
```

Latest result: 18 tests passed in 1.989s.

Covered by `tests/test_medrec_guards.py`:
- Forward-only state DAG rejects illegal jumps.
- `SUMMARY_APPROVED` requires approved `summary_approval` audit.
- `FAXDOC_APPROVED` requires approved `faxdoc_approval` audit.
- Controlled-substance path requires approved `controlled_second_review` audit before `SUMMARY_APPROVED`.
- Audit records include approver, date, `model_version`, and `skill_version`.
- Forced recovery transitions are logged with `[FORCED]`.
- Confirmed-slot memory can be written and read from `medrec.py`.
- Skill docs preserve the no-autonomous-send and never-auto-delete guard language.

Eval harness command:

```bash
python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/eval_medrec.py --gold-as-candidate --json
```

Latest fixture sanity result: 20 fixture cases, 0 fixture errors, gold-as-candidate sanity thresholds passed.

Synthetic E2E command:

```bash
python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/run_synthetic_e2e.py
```

Latest result: final state `DONE`; controlled substance, missing allergy gate, modifier-less daily slot,
two-tier human gate, confirmed-slot memory, fax approval, human-sends-fax state, and no autonomous send all
demonstrated under `evals/e2e/synthetic-assisted-production/`.

OCR/source validation command:

```bash
/Users/kunsu/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
  /Users/kunsu/github/happyjourneyliving/medication-record/scripts/validate_ocr_sources.py
```

Latest result: 4 real local sources inspected with no PHI text saved; 3 scan/fax PDFs require vision, 1 typed Word
source supports text extraction, all carry low-confidence hard-block policy. Evidence:
`evals/ocr/real-source-validation.json`.

Candidate-output run package:

```bash
python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/prepare_candidate_run.py
```

Latest result: 20 synthetic/de-identified candidate prompts generated under
`evals/candidate-runs/golden-20/prompts/`, with outputs expected under
`evals/candidate-runs/golden-20/outputs/`. Score after outputs are generated:

```bash
python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/eval_medrec.py \
  --candidate-dir /Users/kunsu/github/happyjourneyliving/medication-record/evals/candidate-runs/golden-20/outputs
```

Assisted-production pilot package:

```bash
python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/init_pilot_run.py --count 5 --force
```

Latest result: de-identified 5-resident pilot tracker generated under
`evals/pilot/assisted-production/tracker.json`, with runbook at
`evals/pilot/assisted-production-pilot-runbook.md`. This prepares the owner-run 5-10 resident trial after the
remaining candidate-output / OCR / review gates are satisfied.

## Definition-of-Done Scorecard

### A. Safety Enforced In Code

- GREEN - Human gates block `SUMMARY_APPROVED` / `FAXDOC_APPROVED` without matching approved audit.
  Evidence: `test_summary_approval_requires_approved_audit`, `test_faxdoc_approval_requires_approved_audit`.
- GREEN - Forward-only state DAG rejects illegal jumps.
  Evidence: `test_forward_only_state_dag_rejects_illegal_jump`.
- GREEN - Controlled substances require independent second-review audit before summary approval when the flow entered
  `CONTROLLED_SECOND_REVIEW`.
  Evidence: `test_controlled_review_requires_second_review_audit`.
- GREEN - "AI never sends" invariant is documented and covered in golden/e2e evidence.
  Evidence: `test_skill_docs_preserve_no_send_and_no_auto_delete_guards`, `test_synthetic_e2e_reaches_done_with_required_gates`,
  `scripts/eval_medrec.py` no-send assertion.
- GREEN - "Never auto-delete a med" is documented and covered in golden/e2e evidence.
  Evidence: `test_skill_docs_preserve_no_send_and_no_auto_delete_guards`, golden cases
  `case-007-discontinue-tag` / `case-020-update-vanished-drug`, and synthetic E2E pending-discontinuation gate.

### B. Input OCR Ingest

- YELLOW - `ingest-full-med-list` exists and defines per-field confidence / low-confidence hard blocks; real-source
  local validation distinguishes 3 scan/fax PDFs from 1 typed Word source without saving PHI text.
  Evidence: `scripts/validate_ocr_sources.py`, `evals/ocr/real-source-validation.json`,
  `test_default_real_source_validation_writes_deidentified_report`.
  Missing: full field-level OCR/vision extraction outputs for real scan/fax/photo sources with human verification.

### C. Output Quality / Eval Gates

- GREEN - Golden dataset under `evals/golden/`.
  Evidence: `evals/golden/cases.json` contains 20 synthetic/de-identified cases covering standard polypharmacy,
  controlled substances, PRN/no-PRN, modifier-less daily/3x/day, missing fields, SIG missing, pending
  discontinuation, non-oral meds, look-alike/sound-alike, low confidence, quantity conflict, patches, eye drops,
  weekly/every-other-day, hold parameters, fractional dose, and update-mode vanished drug.
- GREEN - Schema-constrained JSON per medication.
  Evidence: `assets/medication-dosage-summary/Medication-Dosage-Summary-Schema.json`, generator/verify skill docs,
  `scripts/eval_medrec.py`, and `scripts/render_summary.py`.
- YELLOW - Per-field metrics.
  Evidence: `scripts/eval_medrec.py` computes drug-name F1 and dose/unit accuracy.
  Missing: candidate outputs generated from `evals/candidate-runs/golden-20/prompts/` and benchmark result.
- YELLOW - Faithfulness check.
  Evidence: `scripts/eval_medrec.py` checks candidate source IDs against source rows.
  Missing: candidate-output benchmark result.
- YELLOW - Controlled-substance flag recall/precision.
  Evidence: `scripts/eval_medrec.py` measures controlled precision/recall and golden cases include brand/generic
  controlled meds.
  Missing: candidate-output benchmark result.
- YELLOW - Total self-check 100%.
  Evidence: `scripts/eval_medrec.py` recounts numeric routine slots and validates fixture totals.
  Missing: candidate-output benchmark result.
- YELLOW - Regression suite blocks threshold breaches.
  Evidence: `scripts/eval_medrec.py --candidate-dir <dir>` exits nonzero on threshold failure, and
  `tests/test_eval_harness.py` covers fixture/harness sanity. Candidate run prompts are generated under
  `evals/candidate-runs/golden-20/`.
  Missing: generated candidate outputs for the full golden suite.

### D. Non-Expert Usability

- GREEN - Two-tier flag display is specified and demonstrated.
  Evidence: `skills/human-gate/SKILL.md`, `evals/e2e/synthetic-assisted-production/human-gate-transcript.md`,
  `test_synthetic_e2e_reaches_done_with_required_gates`.
- YELLOW - Per-resident confirmed-slot memory is implemented in `medrec.py`.
  Evidence: `test_confirmed_slot_memory_round_trip`.
  Missing: update-mode generation eval proving remembered slots suppress repeated `TIME-UNCONFIRMED`.
- GREEN - Resume flow is documented in the orchestrator `SKILL.md`.
  Evidence: `SKILL.md` section "Resume a paused workflow".
- GREEN - Complete synthetic end-to-end run.
  Evidence: `scripts/run_synthetic_e2e.py`, `evals/e2e/synthetic-assisted-production/e2e-report.json`,
  `test_synthetic_e2e_reaches_done_with_required_gates`.

### E. Clinical Sign-Off

- HUMAN - Sonnet review/sign-off package is generated but not yet reviewed/signed.
  Evidence: `evals/review/sonnet-review-package.md`.
  Missing: local Claude Sonnet review result and owner human-gate review after Sonnet pass.

### F. Compliance Basics

- GREEN - Audit records carry approver, date, `model_version`, and `skill_version`.
  Evidence: `test_audit_records_version_fields`.
- YELLOW - BAA/HIPAA status documented in orchestrator and handoff.
  Current owner decision: preparing Anthropic BAA / HIPAA compliance arrangement.
  Missing: owner marks BAA signed/complete.
- GREEN - PHI disk encryption deferred and owner accepted local disk risk.
  Evidence: owner decision recorded in `AGENT-HANDOFF.md` and `SKILL.md`.

### G. Scope

- GREEN - Assisted Production / CLI Phase 1 scope documented; Desktop/Drive parity remains Phase 2.
  Evidence: `AGENT-HANDOFF.md` owner decisions and orchestrator environment notes.
- YELLOW - Owner-run 5-10 resident assisted-production pilot has a de-identified tracker/runbook.
  Evidence: `evals/pilot/assisted-production-pilot-runbook.md`, `evals/pilot/assisted-production/tracker.json`,
  `scripts/init_pilot_run.py`.
  Missing: actual owner-run pilot completion and owner sign-off.

## Next Best Work

1. Generate candidate outputs for all 20 prompts in `evals/candidate-runs/golden-20/prompts/`, save JSON to
   `evals/candidate-runs/golden-20/outputs/`, then run the scoring command in that directory's README.
2. Produce human-verified field-level OCR/vision outputs for 3 real scanned/faxed/photo sources, keeping PHI local.
3. Run local Claude Sonnet against `evals/review/sonnet-review-package.md`, then owner human-gate review.
4. After gates pass, run the 5-10 resident assisted-production pilot using `evals/pilot/assisted-production/`.
