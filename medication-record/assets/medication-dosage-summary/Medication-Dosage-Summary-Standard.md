# Medication Dosage Summary — Standard

> Authoritative formatting + parsing standard for the resident **Medication Dosage Summary**.
> Reverse-engineered from 24 real summaries (Happy Valley Pines residents) on 2026-06-14, reconciled with plan §5.
> Used by `generate-dosage-summary` and `verify-dosage-summary`. PHI throughout — handle accordingly.

When the real corpus and this standard disagree, **this standard wins** — the real documents contain
defects (missing footnotes, blank allergies, inconsistent Total formats) that this standard deliberately fixes.

---

## 1. Header block

```
MEDICATION DOSAGE SUMMARY - <Resident Full Legal Name>
DOB: <M/D/YYYY>        MRN #: <id>
ALLERGIES: <list>
```

| Field | Source (in priority order) | If missing |
|---|---|---|
| Name | Full Med List | — |
| DOB | Full Med List → 602 / LIC603A / insurance card | **Human Gate** |
| MRN # | Full Med List → insurance "Medical Record Number" | **Human Gate** |
| Allergies | Full Med List | **Human Gate — never default to blank or "NKDA"** |

- **Title line**: exactly `MEDICATION DOSAGE SUMMARY - <Name>` on a **single line**. Single spaces, **no trailing
  dash**, no leading spaces. A nickname may follow in parentheses: `Filomena Butera (Minnie)`. Legacy docs that
  split the name onto a second line are a defect — merge to one line.
- **MRN # format**: normalize to `MRN #: <id>` (colon, single space). Real docs sometimes drop the colon or add
  spaces — standardize. If the only identifier available is a Medicare ID or SSN, use that label verbatim
  (`Medicare #`, `SSN #`) — but SSN/Medicare are sensitive PHI; prefer MRN when one exists.
- **Allergies**: if the source does not state allergies, do **not** leave blank → Human Gate. Once confirmed none,
  write `No Known Allergies`. (Most real docs left this blank — that is the defect we fix.)
- Use ASCII colon `:` (not full-width `：`).

---

## 2. Routine medication table

Canonical columns — exactly four time slots, never merged:

```
MEDICATION NAME | AM | NN | PM | BT
```

- **AM** = morning · **NN** = noon · **PM** = evening · **BT** = bedtime.
- One real doc merged `PM/BT` into a single column — **normalize to four separate columns**.
- Each **medication** cell = `<Name> <strength> <instructions>`, kept **verbatim** from the Full Med List
  (preserve dose-escalation schedules with dates, hold conditions, and source tags — see §2.6).
- Each **time cell** = **quantity taken per dose** in that slot — *not* a default of 1, *not* the daily total.

### 2.1 Which time slot(s)? — strict priority order

All modifier matching is **case-insensitive** (`Bedtime` = `bedtime` = `BEDTIME`).

0. **No SIG at all** (only a product name — no route, frequency, or quantity, e.g. `Super Vitamin B Complex`) →
   **Human Gate (`SIG-MISSING`)**. Do **not** apply a default slot or quantity; leave cells blank and flag.
1. **Explicit instructions** → follow exactly.
2. **Time modifiers**: `in evening`/`evening`/`nightly`/`at night`→PM; `at bedtime`/`HS`/`8pm`→BT;
   `before breakfast`/empty stomach/`30 min before`/`7:30am`→AM (mark `*`, §2.4); `with meals`→meal slots;
   `in morning`/`AM`→AM.
3. **Frequency**: `daily`→(per modifier, else AM — see flag below); `2x/day`→AM+PM; `3x/day`→AM+NN+PM;
   `4x/day`→AM+NN+PM+BT; `every other day`→mark `*`; `weekly`/specific weekday→mark `*`.
4. **Nothing above** → fallback **AM** (flagged, see below).

> **Mechanical default + visible flag — the AI never guesses clinical convention.**
> Round-trips against real doctor-signed summaries show experienced preparers often place modifier-less `daily`
> drugs by **clinical/pharmacy convention** that the mechanical rules cannot (and must not) predict — and the
> conventions are **not even consistent** across residents (one resident's `Tamsulosin … daily` sits in PM,
> another's in AM). So the AI must **not** encode a drug→time-of-day lookup. Instead:
> - Apply the mechanical default (modifier-less `daily` → **AM**; `3x/day` → **AM+NN+PM**).
> - **Flag every such placement** as `TIME-UNCONFIRMED` — both in the parse log **and** visibly in the cell by
>   appending `?` (e.g. `1?`), so the human reviewer sees exactly which placements they must confirm or move.
> - These flagged rows are **expected** to be the human's to adjust at the gate. A low mechanical match-rate
>   against legacy docs is normal and correct — it marks the boundary between safe parsing and clinical judgment.
> - Likewise, the `3x/day → AM+NN+PM` split (and any frequency split) is a default the human may redistribute
>   (e.g. a sedating drug to AM+PM+BT). Keep the mechanical split, flag it, let the human decide.
> Resolution: once the human confirms a slot, drop the `?` and the parse-log flag.

### 2.2 Quantity per dose
- Cell = N tabs/caps each time. Example: `2 tab 3x/day` → AM=2, NN=2, PM=2.
- Fractions allowed: `0.5` (half tab).
- Same drug at different dose/time → **separate rows** (e.g., Quetiapine 50 mg AM + 200 mg BT).
- **Quantity must come from the SIG.** If a reference document shows a cell quantity that contradicts the written
  SIG (e.g., SIG says `Take 1 tab daily` but a prior summary cell shows `2`) → **Human Gate (`QTY-CONFLICT`)**.
  Do not silently pick either value.

### 2.3 Non-numeric / non-oral cells — **NOT counted in Total**
Write the route/form word in the cell instead of a number:

Write the route/form word **plus its per-dose count** in the cell (the count makes the cell self-explanatory and
matches real docs, e.g. `Inhaler 2 puffs`). The whole cell is still **excluded from the numeric Total**.

| Form / route | Cell text |
|---|---|
| Inhaler | `Inhaler N puff(s)` (e.g. `Inhaler 2 puffs`) |
| Eye drop | `Eye drop N drop(s)` |
| Nasal spray | `Nasal spray N spray(s)` (spell it `Nasal`, never `Nosal`) |
| Cream / topical | `Cream` |
| Patch | `Patch` (or on/off → §2.5) |
| SubQ insulin, fixed dose | `Insulin` or `Insulin Pen` |
| Sliding-scale insulin | `Insulin` / `per scale` (never a number) |
| Powder (Miralax, Hydrocil) | `Powder` or `Powder Drink` |
| Liquid (Lactulose) | `Drink` |

> Use the exact spelling in this table (route/form cell words are normalized — see §6).

### 2.4 Asterisk marking + the mandatory footnote rule
- Append `*` to a cell value (`1*`) for special situations: before-breakfast/empty stomach, every-other-day,
  weekly/specific-day, crushed, patch on/off straddling slots.
- **One symbol = one meaning per resident.** If a resident needs several distinct annotations, give each its own
  symbol (`*`, `**`, `***`) — never reuse the same symbol for two different meanings (a real doc used `**` for
  both "before breakfast" and a vital-sign hold; that ambiguity is forbidden).
- A bare asterisk inside the **medication name text** (e.g. `... every other day*`) is a name-level marker, not a
  cell value. Carry it into the proper cell marker (`1*`) and footnote it; don't leave a dangling `*` in the name.
- The `?` flag (TIME-UNCONFIRMED, §2.1) is **separate** from `*` and means "slot not yet human-confirmed", not a
  footnoted special case. Don't conflate them.
- **MANDATORY**: every `*` / `**` / `***` used anywhere MUST have a matching line in the Footnotes section (§5).
  (Real docs routinely used `*`/`**` with no footnote — fixing this is required.)

### 2.5 Patch on/off
- Patch worn part of the day (e.g. `12 hrs on & 12 hrs off`): put `Patch*` in the **on** slot and `Patch Off*` in
  the **off** slot (or leave the off slot blank if the schedule is simply "remove later"), and state the on/off
  schedule in the footnote. Normalize the observed literal `on` / `Off` sub-labels to this `Patch*` / `Patch Off*`
  form. Patch cells are non-numeric (excluded from Total).

### 2.6 Source / order tags — keep, never drop
- Hospice-supplied items: append `(hospice order)` or `(by hospice)` to the medication text, verbatim.
- **Suspected discontinuation.** A discontinuation flag in the source (e.g. `(Discontinue)`), or a drug that
  vanished from a new list (update mode, §3B/D6) → do **not** silently keep or delete. Concretely, in the output:
  keep the row, append **`[PENDING DISCONTINUATION]`** to its medication text, leave its dose cells **as read but
  marked** (so the human sees the proposed stop), and **exclude it from the Total** until the Human Gate resolves
  it (see §3). Surface it explicitly at the gate so the human distinguishes a real stop from a read miss.

### 2.7 Nursing / monitoring orders
- Items like `Check blood sugar 2x daily` are not doses: keep the row with **empty** time cells (or as a footnote),
  never assign a count.

### 2.8 Hold / parameter conditions
- A hold or parameter condition (e.g. `Hold if SBP <100 or HR <60`, `Hold for SBP less than 100`) is part of the
  medication cell text and is kept **verbatim** there. It is **not** a time modifier and does **not** change the
  slot or quantity (a `daily` med with a hold condition is still a modifier-less `daily` → AM + `?` flag, §2.1).

---

## 3. Total row

**Unified definition** (replaces the three inconsistent real-world formats `3+1*`, `5+0.5+0.5`, `2*(Before Breakfast) 3.5(AM)`):

- For each time column: `Total` = arithmetic **sum of numeric oral tab/cap counts** in that column.
- **Excluded** from the sum: every non-numeric cell (inhaler, eye drop, patch, insulin, powder, drink, per scale,
  cream, nasal spray) **and** any row marked `[PENDING DISCONTINUATION]` (§2.6) until the gate resolves it.
- Fractions are summed (`0.5 + 0.5 = 1`).
- Empty column → display `0` in the Total cell (do not leave it blank).
- **Asterisked extras** that should not be lumped into the normal count are shown separately:
  `<plain total> (+<N>* <reason>)`.
  - Example: AM has 3 normal tabs + 1 before-breakfast tab → **`AM Total: 3 (+1* before breakfast)`**, with footnote `* 1 tab taken before breakfast`.
- A `?`-flagged (TIME-UNCONFIRMED) cell still counts in its current column's Total; the flag rides along until the
  human confirms the slot.
- **Mandatory self-check**: after computing each column Total, recount the numeric cells in that column and assert
  `sum == displayed total`. Any mismatch (including a legacy doc's arithmetic error) → **Human Gate** — never emit
  a Total you could not reproduce by recounting.

---

## 4. PRN ("as needed") table

```
MEDICATION NAME | INSTRUCTIONS
```

- One row per PRN item, full instruction **verbatim**.
- Non-oral PRN (inhaler, suppository, eye drops, topical, nebulizer) is allowed here.
- **If none**: write exactly one line — `<Resident Name> has No Current PRN Medications.` —
  do **not** leave blank template rows.

---

## 5. Footnotes section

- A bullet list mapping **each symbol used** (`*`, `**`, `***`) to its meaning, plus any free clinical notes
  (e.g., "Takes medications crushed for easier swallowing", "Uses a hospital bed with a half rail").
- Must account for every marker used in the document (see §2.4).

---

## 6. Normalization rules (defects to fix on every generation)

- Trim leading/trailing whitespace in names, cells, and the title; no trailing dash on the title; single-line title.
- One canonical resident-name spelling across title, header, and PRN subtitle
  (corpus had `Alhady` vs `Alhandy` — use the legal spelling consistently).
- ASCII colon `:`, not full-width `：`. Normalize `MRN #: <id>` (§1).
- Route/form cell words use the exact spelling in §2.3 (`Nasal spray`, not `Nosal spray`; `Eye drop`).
- **Remove empty placeholder rows** — a blank row is one where **both** the MEDICATION NAME and its dose/instruction
  cells are empty or whitespace-only. Strip all such rows before output.
- Do **not** carry the letter's management-transition sentence into the summary (that belongs only in the fax letter).

---

## 7. Output shape (what `generate-dosage-summary` emits)

The source of truth is a schema-constrained JSON object following
`Medication-Dosage-Summary-Schema.json`. The human-readable Markdown document is rendered from that JSON and has,
in order: **Header block** (§1) → **Routine table** (§2) → **Total row** (§3) → **PRN table** (§4) →
**Footnotes** (§5). The JSON includes a **parse log** listing every Human-Gate flag raised, so
`verify-dosage-summary` and the human reviewer know exactly what to confirm:

| Flag | Meaning | Raised by |
|---|---|---|
| `MISSING-FIELD` | DOB / MRN / Allergies absent in source | §1 |
| `SIG-MISSING` | medication has a name but no SIG (no route/freq/qty) | §2.1 rule 0 |
| `TIME-UNCONFIRMED` | modifier-less `daily` or a default frequency split (`?` in cell) | §2.1 |
| `QTY-CONFLICT` | cell quantity contradicts the written SIG | §2.2 |
| `PENDING-DISCONTINUATION` | `(Discontinue)` tag or drug vanished in update mode | §2.6 |
| `TOTAL-MISMATCH` | recount ≠ displayed Total | §3 |
| `LOW-CONFIDENCE` | uncertain dose value/unit, frequency, or controlled-medication name; ordinary non-dose uncertainty may be warning-only | reader judgment |

See `Medication-Dosage-Summary-Template.md` for the fill-in skeleton.
