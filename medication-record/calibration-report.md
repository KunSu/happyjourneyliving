# Calibration Report — Medication Dosage Summary & Doctor Fax Letter

> How the standards/templates in `assets/` were derived. Date: 2026-06-14. Local only (not committed).

## 1. Corpus & method

- **Inputs**: 24 real `Medication Dosage Summary.docx` (22 current + 2 discharged residents) and 18 real
  `To Dr. … to Review Full Med List.docx` fax letters, all under `Residents/`.
- **Method**: a CLI Workflow (`calibrate-med-standards`) fanned out **42 Sonnet sub-agents** (one per file),
  each extracting structured observations via `textutil -convert html` (summaries, to preserve table cells) /
  `textutil -convert txt` (letters). Reconciliation + authoring done in the main Opus context.
- **Extraction rate**: 24/24 summaries, 18/18 letters.

## 2. Dosage-summary variation catalogue (what real docs actually do)

| Dimension | Observed variants | Standard's ruling |
|---|---|---|
| Header ID | `MRN #`, `Medicare ID`, `SSN #`, blank, zero-padded, full-width colon | Prefer MRN; keep actual label; missing → Human Gate; ASCII colon |
| Allergies | **frequently blank** / missing cell; sometimes value; one "No known allergies" | Blank is a **defect** → Human Gate; never default |
| Columns | usually `AM·NN·PM·BT`; one merged `PM/BT` + empty 5th col | Always 4 separate columns |
| Per-dose qty | `1`, `2`, `0.5`; multi-tab-per-dose | Cell = qty per dose, not 1, not daily total |
| Non-oral cells | `Inhaler`, `Eye drop`, `Nasal spray`, `Cream`, `Patch`, `Insulin`, `Insulin Pen`, `Powder`, `Powder Drink`, `Drink`, `per scale` | Route word in cell; **excluded from Total** |
| Sliding-scale insulin | cells = `Insulin` (red text, no legend) | `Insulin`/`per scale`, never numeric, excluded |
| Asterisks | `*`,`**`,`***` used **often with no footnote** | Every marker **must** have a footnote (fix) |
| Before breakfast | `1*` + inline `7:30am before breakfast` | `N*` + footnote |
| Every other day | `1*` + `every other day` | `N*` + footnote |
| Weekly / specific day | e.g. Alendronate Sunday-only `*` | `N*` + footnote |
| Patch on/off | `on` / `Patch Off` across columns | Route word + `*` + on/off footnote |
| Hospice source | `(hospice order)`, `by hospice`, Morphine/Lorazepam liquids | Keep tag verbatim |
| Discontinuation | inline `(Discontinue)` flag | Never auto-keep/delete → suspected-discontinuation Human Gate (D6) |
| Dose escalation | inline date-ranged schedule (`1 tab 6/10-6/16, then 2 tab from 6/20`) | Keep verbatim in name |
| Nursing tasks | `Check blood sugar 2x daily` in the table | Keep row, no count |
| **Total row** | `7`; `3.5`; `3+1*`; `5+0.5+0.5`; `2*(Before Breakfast) 3.5(AM)`; two-line splits | **Unified**: numeric oral sum per column; asterisked extras as `3 (+1* reason)`; non-numeric excluded; empty = 0 |
| PRN when none | `No Current PRN MEDICATIONS` line **or** blank template rows | Canonical single line; no blank rows |
| Misc defects | trailing-dash titles, leading spaces, name spelling mismatch (`Alhady`/`Alhandy`), full-width colon, empty placeholder rows | Normalization rules §6 |
| Partially-blank docs | some summaries had all dose cells empty (template stage) | Treat as incomplete → Human Gate |

## 3. Fax-letter findings

Highly consistent across all 18 letters:
- Title `NOTIFICATION TO PHYSICIAN OF MEDICATION USE BY RESIDENT`; `TO/FROM/DATE/RESIDENT` routing block.
- Identical regulatory preamble (CA DSS) and identical **"the ask"** wording (captured verbatim in the standard).
- Sender always `Sally Su, Administrator`, org `Happy Journey Senior Living` managing `Valley Pines Assisted Living`.
- Two-page structure: cover letter + **embedded** dosage summary + `PHYSICIAN SIGNATURE / DATE` line.
- Variable: doctor name + fax#, date, resident block, fax-back number (`408-779-9028` or `408-418-4809`), page count.
- **Situational clause**: "We have recently assumed management of Valley Pines…" — facility-takeover language;
  standard provides an ongoing-resident variant.
- **PHI**: SSN/Medicare printed in plaintext in some letters — standard says prefer MRN, flag at Human Gate.

## 4. Defects this standard deliberately fixes
1. Asterisks without footnotes → every marker now requires a footnote.
2. Blank allergies → Human Gate, never silent blank.
3. Three+ inconsistent Total formats → one unified definition.
4. Blank PRN placeholder rows → single explicit "No Current PRN" line.
5. Name/format inconsistencies → normalization rules.

## 5. Round-trip validation

**Run 1 — Duane Stewart** (source: doctor-signed `From Dr. Robert Magee Full Med List 2026-02-12.pdf`, which is the
cover-letter + embedded summary returned signed). Regenerating per this standard reproduces the header, all 6 rows,
the Total (`AM 3.5 / PM 4`), and the "No Current PRN" line **exactly** — **except** two placements:

| Med | Written instruction | Standard's fallback | Real (doctor-signed) | Verdict |
|---|---|---|---|---|
| Tamsulosin 0.4mg | `Take 2 tab daily` (no modifier) | AM | **PM 2** | gap → fix |
| Aspirin 81mg | `Take 1 tab daily` (no modifier) | AM | **PM 1** | gap → fix |

**Finding**: modifier-less `daily` meds are sometimes placed by clinical/pharmacy convention, not AM. **Fix applied**
to standard §2.1: default AM but **flag "time-of-day unconfirmed"** for human/verify confirmation — the AI never
silently encodes clinical convention. With that rule, the round-trip is consistent (AM proposed + flagged → human
moves Tamsulosin/Aspirin to PM).

**Run 2 — 5 residents via Sonnet round-trips** (John Carey, Robert Eltgroth, Sandra Alamillo, Filomena Butera,
Barbara Wright). **37/52 rows reproduced** by the mechanical rules. Barbara (9/9) was a clean pass. The misses
clustered into two kinds:

1. **Clinical-convention placements** (most misses): preparers place modifier-less `daily` meds and distribute
   `3x/day` by clinical convention the mechanical rules can't predict — and inconsistently (Tamsulosin sits in PM
   for one resident, AM for another). **Decision: do NOT add a drug→time lookup** (unsafe; violates "AI flags,
   human decides"). Instead the standard now defaults mechanically **and flags** every such cell with `?`
   (TIME-UNCONFIRMED) so the human confirms/moves it. These misses are expected and correct.
2. **Genuine gaps — fixed in the standard**: `(Discontinue)` display + Total exclusion (§2.6/§3);
   no-SIG items → `SIG-MISSING` gate (§2.1 r0); quantity-vs-SIG → `QTY-CONFLICT` (§2.2); inhaler/spray cells now
   carry the puff/spray count (§2.3); patch on/off both slots (§2.5); one-symbol-one-meaning + name-level `*`
   (§2.4); mandatory Total recount self-check → `TOTAL-MISMATCH` (§3); expanded/again case-insensitive time
   modifiers, hold conditions (§2.8); title/MRN/blank-row normalization (§1/§6). Parse-log flag table added (§7).

Template cleanup: removed 3 example drug rows from the dosage-summary template (clutter a generator could misread
as real data); fax template needed no change.

Remaining sources for future round-trips: Linda Tierney, Lewis Ponce, Kathryn Hansell, Yetta Miller, Duane Stewart.

## 6. Open items — RESOLVED (2026-06-14, business owner)
- ✅ Unified **Total** format `N (+M* reason)` — confirmed as house style.
- ✅ PRN-none canonical line `<Name> has No Current PRN Medications.` — confirmed.
- ✅ **Fax-back number**: scan of all 18 letters found **no fixed pattern** (two facility lines `408-418-4809` and
  `408-779-9028` used ~50/50; only a weak Feb→`418-4809` / Mar+→`779-9028` drift). Decision: **leave as a
  Human-filled/confirmed field** (suggest most-recent `408-779-9028`, human confirms). Standard updated.
- ✅ Intro: **ongoing-resident variant is the default**; takeover wording only for true takeover cases.
