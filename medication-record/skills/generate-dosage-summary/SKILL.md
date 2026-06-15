---
name: generate-dosage-summary
description: >-
  Turn a resident's Full Medication List into a standardized Medication Dosage Summary for Happy Journey /
  Valley Pines. Use when someone has a new resident's med list, a doctor-returned med list, or a medication
  change and needs the dosage summary built or updated. Produces the summary (Markdown per the house template)
  plus a parse log of everything a human must confirm. Called by the medication-record orchestrator at the
  SUMMARY_DRAFT step. PHI — handle as protected health info; the AI proposes, a human approves later.
---

# Generate Dosage Summary

Build a **Medication Dosage Summary** from a Full Medication List, strictly following the house standard.
You are **drafting** — a human verifies and approves downstream. Your job: faithful transcription + correct
formatting + **honest flagging** of anything uncertain. Never guess clinical timing; flag it instead.

## Read these first
- **Standard (authoritative):** `assets/medication-dosage-summary/Medication-Dosage-Summary-Standard.md`
- **Template (skeleton):** `assets/medication-dosage-summary/Medication-Dosage-Summary-Template.md`
- **JSON schema contract:** `assets/medication-dosage-summary/Medication-Dosage-Summary-Schema.json`

Follow the standard exactly — it covers header fields, slot/quantity rules, non-oral cells, asterisks/footnotes,
patch on/off, hospice/discontinuation tags, the unified Total + self-check, PRN, and every Human-Gate flag.

## Inputs
- The **structured med list from `ingest-full-med-list`** (preferred) — records with per-field confidence and
  `source_reference`. Carry forward every `LOW-CONFIDENCE` field as a flag; never fill a low-confidence number.
  (If you are handed a clean typed text/Word/PDF directly, you may read it with the `pdf`/`docx` skill, but for
  scans/faxes/photos always go through `ingest-full-med-list` first.)
- **Mode**: `new` (first summary) or `update` (existing resident changed meds).
- (update mode) the resident's **current summary** + graph context (from `load-resident-context`), including
  `confirmed_slots`.

## Process
1. **Extract** every medication exactly as written: name + strength + full SIG (instructions). Keep verbatim
   text (hold conditions, date-ranged schedules, hospice tags, "(Discontinue)").
2. **Header (§1)**: fill Name / DOB / MRN # / Allergies from the source. Missing DOB/MRN/Allergies → raise
   `MISSING-FIELD` (do not invent; never default allergies).
3. **Each routine row**: apply §2.1 (slot, in priority order; modifier-less `daily` → AM + `?` flag
   `TIME-UNCONFIRMED`; no SIG → `SIG-MISSING`), §2.2 (qty per dose; conflict → `QTY-CONFLICT`), §2.3 (non-oral
   route word + count), §2.4 (asterisks + footnotes; one symbol = one meaning), §2.5 (patch on/off),
   §2.6 (hospice tag; `(Discontinue)` → keep row + `[PENDING DISCONTINUATION]`), §2.7 (nursing orders),
   §2.8 (hold conditions stay in the cell text). In update mode, if a modifier-less daily drug already has a
   matching human-confirmed slot in the graph, use that slot and do **not** re-raise `TIME-UNCONFIRMED`; mention
   the memory in the parse log as informational evidence.
4. **Total (§3)**: sum numeric oral counts per column; exclude non-numeric and pending-discontinuation rows;
   asterisked extras as `N (+M* reason)`; empty column → `0`; then **recount and self-check** — mismatch →
   `TOTAL-MISMATCH`.
5. **PRN (§4)**: list as-needed meds verbatim; if none → the single line `<Name> has No Current PRN Medications.`
6. **Footnotes (§5)**: one line per symbol used, plus free clinical notes. Every `*`/`**`/`***` must appear here.
7. **Normalize (§6)**: title single line, ASCII colon, `MRN #:` format, strip blank rows, canonical name spelling.

### Update mode (§3B / D6)
- Diff the new list against the current summary into three buckets: **added**, **changed**, **suspected
  discontinuation** (a drug that disappeared). **Never delete a row automatically** — mark vanished drugs
  `[PENDING DISCONTINUATION]` and raise `PENDING-DISCONTINUATION` for the human to confirm (real stop vs read miss).
- Before placing modifier-less daily drugs, read remembered slots:
  ```
  python3 scripts/medrec.py graph confirmed-slots --resident "<name>"
  ```
  If the same drug row (ideally name + strength) has a confirmed slot, reuse it and suppress routine
  `TIME-UNCONFIRMED` for that row. If the drug strength/form changed or the SIG changed meaningfully, do not
  reuse the memory silently — flag it for review.

## Output
1. A **schema-constrained JSON object** following
   `assets/medication-dosage-summary/Medication-Dosage-Summary-Schema.json`. This JSON is the source of truth.
   Include one object per routine medication with `source_id`, drug/dose/unit/frequency fields, `time_slots`,
   `controlled_schedule`, `source_reference`, `field_confidence`, and row-level `flags`.
2. The rendered summary as Markdown filling the template (header → routine table → Total → PRN → footnotes).
   Render it from the JSON; do not maintain a separate manual table that can drift from the JSON. Use:
   ```
   python3 scripts/render_summary.py <summary.json> --out <summary.md>
   ```
3. A **parse log** in the JSON: a list of every flag raised, each as
   `{flag, medication_or_field, detail, blocking}` using the §7 flag names (`MISSING-FIELD`, `SIG-MISSING`,
   `TIME-UNCONFIRMED`, `QTY-CONFLICT`, `PENDING-DISCONTINUATION`, `TOTAL-MISMATCH`, `LOW-CONFIDENCE`). If no flags,
   use an empty list.
4. `human_gate_prompt` asking for explicit approval or changes, and `external_send_actions: []`.
5. Save the JSON, Markdown, and any render notes to the working output for this resident, then hand off to
   `verify-dosage-summary`.

Do **not** present for approval yourself — that is the human-gate step. Just draft honestly and flag.
