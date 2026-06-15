---
name: verify-dosage-summary
description: >-
  Double-check a drafted Medication Dosage Summary against its source Full Medication List before a human
  approves it. Use right after generate-dosage-summary, at the SUMMARY_VERIFIED step of the medication-record
  workflow. Does two things: (1) faithful-transcription check — every line traces to the source, nothing
  invented, numbers/units correct, Total recomputed; (2) clinical-safety advisory — surfaces dose/interaction
  concerns AS SUGGESTIONS for the human, never as decisions. PHI throughout. The AI flags; the human decides.
---

# Verify Dosage Summary

Catch errors before a human sees the draft, and surface (but never decide) clinical concerns.

## Read these first
- **Standard:** `assets/medication-dosage-summary/Medication-Dosage-Summary-Standard.md`
- The **draft summary JSON**, rendered Markdown summary, and parse log (from `generate-dosage-summary`).
- The **original Full Med List** (the source of truth).

## Part 1 — Faithful-transcription check (objective)
Go line by line. For each routine + PRN row, confirm:
- The medication, strength, and SIG match the source **verbatim** — nothing added, dropped, or paraphrased.
- The slot placement follows the standard's §2.1 rules; modifier-less/`?`-flagged cells are correctly flagged.
- The quantity per dose (§2.2) matches the SIG; fractions preserved; conflicts flagged `QTY-CONFLICT`.
- Non-oral cells use the exact §2.3 wording; asterisks each have a footnote (§2.4/§5); patch on/off per §2.5;
  hospice tags and `[PENDING DISCONTINUATION]` preserved (§2.6).
- **Recompute every Total independently** (§3 self-check). Any mismatch → fix or flag `TOTAL-MISMATCH`.
- Header fields present or flagged `MISSING-FIELD`; normalization (§6) applied.
Fix mechanical errors directly; for anything needing a human call, keep the flag.

## Part 2 — Clinical-safety advisory (suggest only)
You are **not** making clinical decisions (plan D2). Surface, as **suggestions for the human reviewer**:
- Doses that look outside a usual range, obvious duplicate therapy (e.g., same drug twice), or notable
  interaction pairs you recognize.
- Frame each as: *"For the reviewer to check with the pharmacy/physician: …"* — never "this is wrong / change it".
- If you genuinely have no concern, say so. Do not invent risks to seem thorough.
- (When a clinical reference source is wired up later, cite it; until then, advisory is from general knowledge
  and must be treated as a prompt for human verification, not an answer.)

## Controlled substances
If the summary contains any Schedule II–IV drug (morphine, oxycodone, hydrocodone, lorazepam, alprazolam,
tramadol, etc.), tell the orchestrator that `controlled-substance-review` must run **before** the human gate.

## Output
- The **corrected summary**.
- The corrected schema JSON. The Markdown summary must remain a render of that JSON.
  Re-render with `python3 scripts/render_summary.py <summary.json> --out <summary.md>` after corrections.
- An **issue list**: each item `{type: transcription | total | flag | clinical-advisory, location, what, suggestion, needs_human: yes/no}`.
- A one-line verdict: ready for human gate (with N items to review), or send back to draft (with reasons).
