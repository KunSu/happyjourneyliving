---
name: load-resident-context
description: >-
  Load everything known about a resident before an update or archive — their knowledge-graph record, current
  Medication Dosage Summary, and prior doctor correspondence. Use at the start of the update flow (medication
  change) or the archive flow (discharge) in the medication-record workflow, so changes are made against full
  context rather than from scratch. PHI throughout.
---

# Load Resident Context

Gather the resident's existing record so an update/archive is informed, not blind.

## Process
1. **Knowledge graph** — read the resident node:
   ```
   python3 scripts/medrec.py graph show --resident "<name>"
   ```
   Gives DOB / MRN / allergies / status, the **version history** (each dosage summary version + approver + diff),
   **correspondence** (fax-out/in with doctors), and `confirmed_slots` (human-confirmed medication time slots
   that suppress repeated `TIME-UNCONFIRMED` flags on update runs). Also read `data/changelog/<slug>.md` for the
   human-readable log.
2. **Current dosage summary** — the latest approved summary for the resident (Phase 1: local working output;
   Phase 2: the resident's Drive folder root).
3. **Prior correspondence** — recent "To Dr. …" letters and any doctor replies (for tone + which doctor + what was
   last asked).
4. **Workflow state** — `python3 scripts/medrec.py state get --resident "<name>"` (is something mid-flight?).

## Output
A compact context bundle: `{demographics, allergies, current_summary, version_history, last_correspondence,
confirmed_slots, open_state}`. Hand this to `generate-dosage-summary` (update mode) or the archive flow. Flag
anything stale or missing (e.g., no current summary on file) for the human.
