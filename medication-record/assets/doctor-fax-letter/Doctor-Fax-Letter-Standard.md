# Doctor Fax Letter — Standard

> Authoritative spec for the **fax-ready Word document** sent to a resident's physician to review/sign the
> Full Medication List. Reverse-engineered from 18 real "To Dr. … to Review Full Med List" letters on 2026-06-14.
> Used by `generate-fax-letter` / `verify-fax-letter`. Output is **.docx** (via the docx skill). PHI throughout.

**The AI never sends this.** It produces the Word document only; a human reviews, approves, and faxes it (plan D4).

---

## 1. Document shape

A **single Word document** of 2+ pages:
- **Page 1** — the cover letter (sections §3).
- **Page 2+** — the **embedded** Medication Dosage Summary + PRN table + a physician signature line.

The cover says "Attached is a summary…", but the summary is embedded in the *same* file — that is intentional
(the doctor signs the embedded summary and faxes the whole thing back).

---

## 2. Fixed facility constants (do not parameterize unless told)

| Constant | Value |
|---|---|
| Document title | `NOTIFICATION TO PHYSICIAN OF MEDICATION USE BY RESIDENT` |
| Sender | `Sally Su, Administrator` |
| Managing org | `Happy Journey Senior Living` |
| Facility | `Valley Pines Assisted Living` |
| Regulatory basis | California Dept. of Social Services (DSS); California **Title 22** |
| Facility address | 545 E Main Ave, Morgan Hill, CA 95037 · Phone 408-779-2855 |
| Fax-back number | **Human-filled / confirmed field — no fixed default** (see note) |

> **Fax-back number has no reliable pattern.** Across 18 letters two facility lines were used ~50/50:
> `408-418-4809` (the letterhead fax) and `408-779-9028`. Weak temporal signal only: Feb-2026 letters trended to
> `408-418-4809`, Mar-2026-onward to `408-779-9028` — not deterministic. Therefore `{{fax_back_number}}` is a
> **required Human-Gate field**: pre-fill the most recent known value (`408-779-9028`) as a suggestion but the
> human must confirm/override before the letter is faxed. (Doctor fax numbers in the TO block are unrelated.)

---

## 3. Cover-letter sections (in order)

1. **Title** — `NOTIFICATION TO PHYSICIAN OF MEDICATION USE BY RESIDENT`
2. **Routing block**
   ```
   TO
   {{doctor_name}}                          Fax#: {{doctor_fax_number}}
   FROM
   Sally Su, Administrator
   DATE
   {{date M-D-YYYY}}
   RESIDENT
   {{resident_full_name}}                   MRN# {{resident_mrn}}
   ```
3. **Regulatory context** (verbatim):
   > The Department of Social Services requires the primary care physician for each resident is aware of all
   > medications taken by that resident (this includes prescription and over-the-counter medications as well as
   > vitamins, minerals, and herbal medications).
4. **Greeting** — `Dear Dr. {{doctor_last_name}},`
5. **Introduction** — `This is Sally Su from Happy Journey Senior Living. We have recently assumed management of Valley Pines Assisted Living, where {{Mr./Ms.}} {{resident_full_name}} resides.`
   - ⚠️ The "recently assumed management" clause is **situational** (facility-takeover). For an ongoing resident,
     use the variant: `This is Sally Su from Happy Journey Senior Living at Valley Pines Assisted Living, where {{Mr./Ms.}} {{resident_full_name}} resides.`
6. **Compliance body** — `To ensure compliance with California Title 22 medication requirements, we are reconciling {{Mr./Ms.}} {{resident_last_name}}'s medication records. Attached is a summary of the medications and dosages {{he/she}} has been taking.`
7. **The ask** (verbatim — this exact wording is consistent across all 18 letters):
   > Please review the list and, if accurate, sign and date it for our records. If any changes are needed, please
   > note them on the list and return a signed copy or provide an updated, complete medication list. We will follow
   > your orders accordingly.
8. **Closing** — `Thank you for your time and support.`
9. **Sign-off** — `Best regards, Sally Su`
10. **Fax-back line** —
    ```
    Please Fax Back to: {{fax_back_number}}
    Total Page: ___{{total_pages}}____
    ```

## 4. Embedded summary page (page 2+)

- The approved **Medication Dosage Summary** (header + routine table + Total + PRN), per the
  `Medication-Dosage-Summary-Standard.md`.
- End with the physician signature line:
  ```
  PHYSICIAN SIGNATURE:  _______________________________________   DATE:  ____________
  ```

---

## 5. Gender / honorific handling
- Derive `Mr./Ms.` and `he/she/his/her` from resident record; if unknown → Human Gate (don't guess).

## 6. PHI note
- Real letters printed SSN / Medicare ID in plaintext on both pages. **Prefer MRN.** Include SSN/Medicare only when
  it is the sole identifier and the doctor needs it; flag it at Human Gate. Treat the whole document as PHI.

See `Doctor-Fax-Letter-Template.md` for the fill-in letter. A `.docx` master can be generated from it via the docx skill.
