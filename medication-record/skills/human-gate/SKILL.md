---
name: human-gate
description: >-
  Present a drafted-and-verified artifact (Medication Dosage Summary or doctor fax letter) to a human for
  explicit approval, and record that approval. Use at every approval point in the medication-record workflow
  (SUMMARY_APPROVED, FAXDOC_APPROVED, controlled-substance sign-off). This step BLOCKS — nothing advances
  until a human explicitly approves. Every approval or return is written to the audit log and changelog. The
  whole point: a staff member who does not know the workflow can review and approve in plain language.
---

# Human Gate

A blocking approval checkpoint. You present; the human decides; you record the decision. Never advance the
workflow on your own.

## Inputs
- The **artifact** (dosage summary, or fax-ready Word letter).
- The **gate type**: `summary_approval` | `faxdoc_approval` | `controlled_second_review`.
- The **issue list / flags** from verify (and, for controlled meds, the second-review diff).
- The **resident name** and (ask if unknown) the **approver's name**.

## How to present (plain language, for a non-expert)
1. Show the artifact clearly (render the summary table / show the letter).
2. Give a short **"What to check"** list in everyday words — e.g.:
   - "Allergies — confirm these are right (or tell me if there are none)."
   - "These doses are placed in the morning by default and marked `?` — confirm the time of day or move them."
   - "This drug looks like it may have been stopped — keep it or remove it?"
   - For a fax letter: "Confirm the doctor, the fax number, and the fax-back number."
3. Use a **two-tier flag display**:
   - **Blocking safety-critical flags**: show each one separately with the medication/field, why it matters, and
     exactly what the human must confirm. Blocking flags include `QTY-CONFLICT`, `TOTAL-MISMATCH`,
     `PENDING-DISCONTINUATION`, `MISSING-FIELD`, `SIG-MISSING`, and `LOW-CONFIDENCE` for dose value, dose unit,
     frequency, or controlled-medication name.
   - **Routine placement flags**: group routine `TIME-UNCONFIRMED` / visible `?` placements into a compact list
     by medication. Ask the human to confirm or move the slots, but do not bury safety-critical items in this list.
4. Include clinical advisories in a separate short section labeled as reviewer prompts, not decisions.
5. Ask exactly: **"Approve as-is, or tell me what to change?"** Then **stop and wait.**

## On the human's response
- **Approved** → record it, then advance state:
  ```
  python3 scripts/medrec.py audit add --resident "<name>" --gate <gate> \
      --approver "<who>" --item "<what, e.g. Dosage Summary 2026-06-14>" \
      --decision approved --model-version "<model>" --skill-version "<skill version>" \
      --notes "<any notes>"
  python3 scripts/medrec.py state set --resident "<name>" --to <next state>
  ```
  (next state: summary_approval → `SUMMARY_APPROVED`; faxdoc_approval → `FAXDOC_APPROVED`.)
  If the human confirms a `TIME-UNCONFIRMED` slot, immediately remember it so future update-mode runs do not
  re-flag the same drug:
  ```
  python3 scripts/medrec.py graph confirm-slot --resident "<name>" \
      --medication "<drug row label, ideally name + strength>" --slot "<AM|NN|PM|BT|...>" \
      --confirmed-by "<who>" --source-sig "<original SIG>" --notes "<optional>"
  ```
- **Changes requested** → capture the comments, record a `returned` audit entry, set state back to the matching
  `*_DRAFT`, and route back to the generate/verify skill with the human's notes:
  ```
  python3 scripts/medrec.py audit add --resident "<name>" --gate <gate> --approver "<who>" \
      --item "<what>" --decision returned --model-version "<model>" --skill-version "<skill version>" \
      --notes "<their change requests>"
  python3 scripts/medrec.py state set --resident "<name>" --to <SUMMARY_DRAFT | FAXDOC_DRAFT>
  ```

## Hard rules
- **Block.** No approval = no advance. Don't infer approval from silence or a vague reply — if unclear, ask again.
- **Record every decision** (approved *and* returned) — the audit trail is a compliance requirement (Title 22).
- Ask for the **approver's name** if you don't have it; an audit record without an approver is invalid.
- The AI never sends anything externally — after `faxdoc_approval`, a **human** faxes the letter.
