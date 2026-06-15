---
name: ingest-full-med-list
description: >-
  Read a resident's Full Medication List from any source — a typed pharmacy report (PDF/Word), a scanned or faxed
  page, or a phone photo of a med list or pill bottles — and turn it into a clean, structured medication list with
  a confidence on every field. Use as the FIRST step (INGESTED) of the medication-record workflow whenever the
  source is an image/scan/fax or any document whose numbers must be read carefully. It does NOT format the dosage
  summary (that is generate-dosage-summary) — it extracts faithfully and flags anything it could not read with
  confidence so a human confirms it. PHI throughout.
---

# Ingest Full Med List (OCR + input-quality gate)

Get the medications off the page **accurately**, and be honest about what you couldn't read. Mis-reading a `mcg`
as `mg`, or a `5` as `15`, is a patient-safety error — so every uncertain field is flagged, never guessed.

## Read the source by type
- **Typed PDF / Word** → use the **`pdf`** / **`docx`** skill (text is reliable).
- **Scan / fax / photo (image, or image-only PDF)** → read it with **vision** (the Read tool renders the image).
  Read carefully; scanned faxes lose detail and handwriting is hard.
- If there are **multiple pages**, read them all. If a page is too blurry to read, say so — don't invent its contents.

## Extract — one record per medication, with per-field confidence
For each medication capture: `name`, `strength` (value + unit), `sig` (full instruction verbatim), `route`,
`frequency`, and whether it's PRN / controlled. For **each field** assign a confidence:

| Confidence | When | Action |
|---|---|---|
| **high** | typed, crisp, unambiguous | use as-is |
| **medium** | legible but slightly unclear, or inferred from context | use, but list in the quality report |
| **low** | blurry, handwritten, or ambiguous — especially dose values, units (mg/mcg/units/mEq), frequency, decimals, controlled-medication names, look-alike drug names | **do NOT commit a value** — leave it blank and raise `LOW-CONFIDENCE` for the human |

**The input-quality gate:** if the overall source is poor (many low-confidence fields, or key numbers unreadable),
say so plainly and require the human to confirm each low-confidence field **before** anything proceeds to a summary.
A low-quality photo must never silently produce dosage numbers.

Hard-block fields: low confidence on dose value, dose unit, frequency, or controlled-medication name blocks the
workflow until a human confirms/fills the field. Ordinary non-dose text may be carried as a warning.

## Cross-check when you can
If a second source is available (insurance card for MRN, a 602/LIC603A, a CVS/pharmacy printout), use it to
corroborate uncertain fields — but record where each value came from.

## Output
1. A **structured med list**: array of records `{name, strength, sig, route, frequency, prn, controlled,
   field_confidence: {name, strength, sig, ...}, source_reference}` (e.g. `source_reference: "page 2, line 14"`).
2. A short **quality report**: overall source quality (good / mixed / poor), and the list of `LOW-CONFIDENCE`
   fields the human must confirm.
3. Advance state to `INGESTED` (`python3 scripts/medrec.py state set --resident "<name>" --to INGESTED`), then
   hand the structured list to `generate-dosage-summary`. Carry every `LOW-CONFIDENCE` flag forward into its parse log.

> Scope: this reads and flags. It does not decide clinical timing or build the summary — that's downstream. When a
> number is unreadable, the right output is a flag and a question, not a guess.
