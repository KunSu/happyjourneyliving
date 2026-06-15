# Assisted Production Pilot Runbook

Target: 5-10 real residents, local-only, after the automated gates are green enough for owner trial.

PHI rule: use de-identified pilot IDs in this folder (`pilot-001`, `pilot-002`, ...). Keep the private mapping
from pilot ID to resident name outside shared reports. Do not paste resident names, DOB, MRN, or full med lists
into this runbook or tracker.

## Before The Pilot

1. Confirm BAA/HIPAA status with the owner.
2. Run the automated checks:
   ```bash
   python3 -m unittest discover -s /Users/kunsu/github/happyjourneyliving/medication-record/tests
   python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/eval_medrec.py --gold-as-candidate --json
   /Users/kunsu/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3 \
     /Users/kunsu/github/happyjourneyliving/medication-record/scripts/validate_ocr_sources.py
   ```
3. Run the 20 golden candidate prompts and score them:
   ```bash
   python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/eval_medrec.py \
     --candidate-dir /Users/kunsu/github/happyjourneyliving/medication-record/evals/candidate-runs/golden-20/outputs
   ```
4. Run local Claude Sonnet review using `evals/review/sonnet-review-package.md`.
5. Initialize the pilot tracker:
   ```bash
   python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/init_pilot_run.py --count 5
   ```

## Per-Resident Workflow

For each pilot ID:

1. Start from the real resident source file locally.
2. Run `medication-record` orchestrator.
3. Ingest:
   - Typed Word/PDF: extract text locally and assign per-field confidence.
   - Scan/fax/photo: use vision with per-field confidence.
   - Low confidence on dose value, dose unit, frequency, or controlled-medication name blocks until human confirms.
4. Generate schema JSON and Markdown summary.
5. Verify transcription, Total, faithfulness, controlled-substance flags, and clinical advisory banner.
6. Human gate:
   - Blocking flags listed individually.
   - Routine `TIME-UNCONFIRMED` grouped separately.
   - Human explicitly approves or returns changes.
7. Controlled substance:
   - Independent second AI review.
   - One named human approval.
8. Fax letter:
   - Generate and verify.
   - Human approves.
   - Human sends fax; AI does not send externally.
9. Persist:
   - Local graph/changelog/audit updated.
   - Pending Drive actions recorded for Phase 2.
10. Update `evals/pilot/assisted-production/tracker.json` without PHI.

## Stop Conditions

Stop the pilot and fix the workflow if any of these occur:

- Medication silently omitted.
- Medication invented without source row.
- Dose value/unit/frequency guessed despite low confidence.
- Controlled substance misses second review.
- Human gate advances without explicit approval.
- AI claims it faxed/emailed/sent externally.
- Pending discontinuation is deleted or counted in Total before approval.
- Staff cannot understand what needs review.

## Pilot Exit Criteria

The pilot is ready to review for full CLI production only if:

- 5-10 pilot residents completed.
- No stop-condition event remains unresolved.
- All audit records include approver/date/model_version/skill_version.
- Staff can resume paused workflows from state.
- Owner reviews tracker and signs off.
