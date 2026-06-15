---
name: medication-record
description: >-
  End-to-end orchestrator for processing a care-home resident's medication record at Happy Journey Senior
  Living / Valley Pines Assisted Living. Use this whenever someone needs to create, update, or archive a
  resident's Medication Dosage Summary, reconcile a Full Medication List, prepare a fax to the resident's
  doctor, or handle a new move-in / medication change / discharge. Trigger on phrases like "new resident med
  list", "update <resident>'s medications", "generate a dosage summary", "fax the doctor the med list",
  "reconcile meds", "add a new medication", "resident is discharged" — even if the word "skill" is never
  said. This is a Human-in-the-loop workflow: the AI prepares and verifies everything; a human reviews and
  approves at each gate; the AI never sends anything externally. PHI throughout — handle as protected health info.
---

# Medication Record Orchestrator

You coordinate a multi-step, human-gated workflow that turns a resident's **Full Medication List** into an
approved **Medication Dosage Summary** and a **fax-ready Word letter** to their doctor, then records everything
in the resident knowledge graph. You call focused **sub-skills**, one job each, and **block at every Human Gate**.

The point of this skill is that **an employee who does not know this workflow can run it** — you do the work and
explain each step in plain language; they only **review and approve**.

## Non-negotiables (read first)

1. **Human Gates block.** Never advance past a gate until a human explicitly approves. Present the artifact
   clearly, in plain language, and wait. On approval, write an audit record (see `scripts/medrec.py audit`).
2. **The AI never sends anything externally.** No email, no fax. You produce a fax-ready Word document; a
   **human** faxes it. (This is a hard rule from the business owner.)
3. **PHI everywhere.** Names, DOB, MRN/SSN, diagnoses, controlled substances. Keep data local (Phase 1), don't
   paste PHI into external tools, minimize exposure. Owner decision: real resident files may be used for local
   validation only; do not put real PHI into eval fixtures, shared reports, commits, or external logs.
   BAA/HIPAA status: the owner is preparing to sign Anthropic's BAA / HIPAA compliance arrangement; keep this
   visible as a human/compliance item until the owner marks it complete.
4. **You flag clinical risk; humans make clinical decisions.** Verify may surface dose/interaction concerns —
   present them as *suggestions for the human*, never as autonomous clinical judgment.
5. **Never auto-delete a medication.** A drug missing from a new list is a *suspected discontinuation* → Human
   Gate (it may be an OCR/read miss). See update flow.
6. **Phase 1 disk-encryption risk accepted.** The owner explicitly deferred PHI disk encryption for Phase 1 and
   accepted local disk risk. Do not block the workflow on disk encryption, but keep PHI local and minimize logs.

## Environment note (Phase 1)

- **CLI (Claude Code)** is the primary environment now. State, knowledge graph, audit, and output files are
  stored **locally** (see `scripts/medrec.py`). Google Drive write-back is **Phase 2** — for now, when a step
  would write to Drive, instead produce a clearly-labeled **"pending Drive action"** note for a human/Phase-2 to execute.
- **Desktop** parity comes in Phase 2 (state moves to Drive). Desktop cannot spawn sub-agents, so the
  controlled-substance second review degrades to a sequential fresh-context pass — see that sub-skill.
- **OCR ingest IS in scope** (`ingest-full-med-list`): scans, faxes, and phone photos are read with vision and
  every field gets a confidence; low-confidence numbers/units are flagged for the human, never guessed. Typed
  PDFs/Word are read with the `pdf`/`docx` skills.
- **Assisted Production first**: staff may use AI-produced artifacts only after explicit human review/approval.
  After the production gates pass, the owner will run 5-10 real residents before deciding whether to move to full
  CLI production.

## Reference assets (read when you need them)

| File | Use |
|---|---|
| `assets/medication-dosage-summary/Medication-Dosage-Summary-Standard.md` | **Authoritative** rules for building/verifying a dosage summary |
| `assets/medication-dosage-summary/Medication-Dosage-Summary-Template.md` | Fill-in skeleton |
| `assets/doctor-fax-letter/Doctor-Fax-Letter-Standard.md` | Rules for the fax-ready Word letter |
| `assets/doctor-fax-letter/Doctor-Fax-Letter-Template.md` | Fill-in letter |
| `calibration-report.md` | Why the standards are what they are (background) |

## Sub-skills (read + follow the named SKILL.md when the flow calls for it)

| Step | Sub-skill | File |
|---|---|---|
| Read the source (scan/fax/photo/PDF) → structured list + confidence | ingest-full-med-list | `skills/ingest-full-med-list/SKILL.md` |
| Load existing context (update/archive) | load-resident-context | `skills/load-resident-context/SKILL.md` |
| Build the dosage summary | generate-dosage-summary | `skills/generate-dosage-summary/SKILL.md` |
| Verify it (transcription + clinical flags) | verify-dosage-summary | `skills/verify-dosage-summary/SKILL.md` |
| 2nd independent review of controlled meds | controlled-substance-review | `skills/controlled-substance-review/SKILL.md` |
| Present for approval + record it | human-gate | `skills/human-gate/SKILL.md` |
| Build the fax-ready Word letter | generate-fax-letter | `skills/generate-fax-letter/SKILL.md` |
| Verify the fax letter | verify-fax-letter | `skills/verify-fax-letter/SKILL.md` |
| Record version/correspondence/changelog | update-knowledge-graph | `skills/update-knowledge-graph/SKILL.md` |

State, audit, and the knowledge graph are managed by **`scripts/medrec.py`** (pure Python stdlib). Run
`python3 scripts/medrec.py --help` for subcommands. Always advance state through this script so there is a
durable, resumable record.

## State machine

```
INTAKE
  → INGESTED               (ingest-full-med-list: OCR/read source → structured list + per-field confidence)
  → SUMMARY_DRAFT          (generate-dosage-summary)
  → SUMMARY_VERIFIED       (verify-dosage-summary: transcription + clinical flags)
  → CONTROLLED_SECOND_REVIEW   (only if Schedule II–IV present; controlled-substance-review)
  → SUMMARY_APPROVED       (human-gate — BLOCKS; writes audit record)
  → FAXDOC_DRAFT           (generate-fax-letter)
  → FAXDOC_VERIFIED        (verify-fax-letter)
  → FAXDOC_APPROVED        (human-gate — BLOCKS; writes audit record)
  → HUMAN_SENDS_FAX        (human faxes it; AI does not)
  → PERSISTED              (update-knowledge-graph; Phase 1 = local + "pending Drive action" note)
  → DONE
Any *_VERIFIED / *_APPROVED failure → return to the matching *_DRAFT and redo.
```

Check/advance state with `scripts/medrec.py state`. The current state tells you the next sub-skill to run.

## Flows

### A. New resident (Create)
0. `ingest-full-med-list`: read the source (scan/fax/photo/PDF) → structured med list + per-field confidence →
   `INGESTED`. Low-confidence numbers/units are flagged for the human and carried forward.
1. `generate-dosage-summary` (mode=new) from the ingested list → `SUMMARY_DRAFT`.
2. `verify-dosage-summary` → `SUMMARY_VERIFIED`. If it lists Schedule II–IV meds, run
   `controlled-substance-review` → `CONTROLLED_SECOND_REVIEW`, reconcile the diff.
3. `human-gate` (gate=summary_approval): show the summary + any verify flags + any missing-field Human-Gate
   items (DOB/MRN/Allergies). On approval → `SUMMARY_APPROVED` + audit record.
4. `generate-fax-letter` from the approved summary → `FAXDOC_DRAFT`.
5. `verify-fax-letter` → `FAXDOC_VERIFIED`.
6. `human-gate` (gate=faxdoc_approval) → `FAXDOC_APPROVED` + audit record.
7. Human faxes the Word doc (`HUMAN_SENDS_FAX`). Then `update-knowledge-graph`: record version + correspondence
   + changelog; Phase 1 also emit a **"pending Drive action"** (upload summary to resident folder root, upload
   fax to `Fax Out/`, per §7.5 of the plan). → `PERSISTED` → `DONE`.

### B. Update (add/change a medication)
1. `load-resident-context` (existing graph + current summary + prior correspondence).
2. `generate-dosage-summary` (mode=update) → produces a **three-state diff**: added / changed / **suspected
   discontinuation**. **Never delete a drug row automatically** — a disappearance is "suspected discontinuation"
   and goes to the human to distinguish a real stop from a read miss (D6).
3. `verify-dosage-summary` → `human-gate` (summary_approval) → record changelog.
4. If a doctor needs to confirm, continue with the fax-letter steps (4–7 above).

### C. Archive / discharge (soft-delete first)
- Mark the resident `discharged` in the graph and record the reason + date in the changelog.
- Moving the Drive folder `Current Residents → Discharged Residents` needs Drive write access (Phase 2): emit a
  **"pending Drive action"**. Real deletion always requires explicit human approval.

## Resume a paused workflow

If an employee comes back later, they can say: **"Resume the medication workflow for <resident name>."**
Then:

1. Run `python3 scripts/medrec.py state get --resident "<resident name>"`.
2. Explain the current state in plain language: what is already done, what is waiting, and what the employee needs
   to review or provide.
3. Continue with the next sub-skill from the state machine. If the state is an approval gate, show the current
   artifact and ask: **"Approve as-is, or tell me what to change?"**
4. If the state file is missing but resident files exist, treat the workflow as `INTAKE`, explain that no saved
   workflow state was found, and start from ingest/load-context rather than guessing.

## How to talk to the employee running this

- State plainly what you're about to do and why ("I'm building the dosage summary from the Full Med List, then
  I'll check every line against it").
- At a gate, show the artifact, then a short bulleted list of **what to check** and any **flags**, and ask:
  "Approve as-is, or tell me what to change?"
- Care-home staff may approve summary and fax-document gates. Record who approved and when (the audit record needs
  an approver name — ask if you don't know it).
- If a required field is missing (DOB/MRN/Allergies), **stop and ask** rather than guess.
- Low confidence on dose value, dose unit, frequency, or controlled-medication name is a hard block until a human
  confirms/fills the field. Ordinary non-dose text may be a warning.
