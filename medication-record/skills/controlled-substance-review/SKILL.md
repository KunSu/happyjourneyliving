---
name: controlled-substance-review
description: >-
  Independent second review of any Schedule II–IV controlled medication on a dosage summary, before the human
  approval gate. Use whenever a Medication Dosage Summary contains a controlled substance (morphine, oxycodone,
  hydrocodone, fentanyl, lorazepam, alprazolam, clonazepam, diazepam, tramadol, etc.), at the
  CONTROLLED_SECOND_REVIEW step of the medication-record workflow. A fresh, independent reviewer re-derives the
  dose/unit/frequency from the original source and the results are diffed. PHI throughout; controlled meds are the
  highest-risk transcription point.
---

# Controlled Substance Review

A **second, independent** check of controlled meds. The reviewer must **not** see the first pass — it re-derives
the numbers from scratch so two independent reads can be compared. Then a human confirms (plan D3).

## When this runs
After `verify-dosage-summary`, if the summary lists any **Schedule II–IV** drug. Common ones: morphine, oxycodone,
hydrocodone, oxymorphone, hydromorphone, fentanyl, methadone, codeine, buprenorphine; lorazepam, alprazolam,
clonazepam, diazepam, temazepam, zolpidem; tramadol, pregabalin. If unsure whether a drug is controlled, treat it
as controlled and review it.

## How to run the independent review
- **CLI (primary):** dispatch a **subagent with a blank context** (the Agent tool). Give it ONLY: the original
  source (Full Med List scan/PDF) and the list of controlled medication names — **not** the first pass's results.
  Ask it to read the source and report, for each controlled drug, the **dose, unit, frequency, and route** it sees.
- **Desktop (no subagents):** do a **sequential fresh pass** — re-open the original source and re-derive the
  controlled rows from scratch *without* referring to the first summary. State explicitly that this is the
  independent pass.

## Diff + gate
1. Compare the second read against the first summary's controlled rows, field by field (dose / unit / frequency /
   route). Highlight **every** difference, however small (a `5` vs `15`, `mg` vs `mcg` matters).
2. Present the diff at a **Human Gate** (`controlled_second_review`): the human checks against the original source
   and resolves each difference.
3. Record the outcome with an audit entry:
   ```
   python3 scripts/medrec.py audit add --resident "<name>" --gate controlled_second_review \
       --approver "<who>" --item "<controlled meds reviewed>" --decision approved \
       --notes "<diffs found / resolution>"
   ```
   Only then may the workflow proceed to `SUMMARY_APPROVED`.

## Hard rules
- The second reviewer is **independent** — never feed it the first result.
- Any unresolved difference **blocks** approval.
- This supplements, never replaces, the human's judgment.
