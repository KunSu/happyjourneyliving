---
name: verify-fax-letter
description: >-
  Double-check the fax-ready Word letter to a doctor before a human approves and faxes it. Use right after
  generate-fax-letter, at the FAXDOC_VERIFIED step of the medication-record workflow. Confirms the embedded
  summary matches the approved one, every placeholder is filled, and the standard wording is intact. PHI throughout.
---

# Verify Fax Letter

Catch errors in the fax document before it reaches the human gate.

## Read these first
- **Standard:** `assets/doctor-fax-letter/Doctor-Fax-Letter-Standard.md`
- The drafted `.docx` (read with the **docx skill**) and the **approved** dosage summary.

## Checks
- **Embedded summary is identical** to the approved summary — same meds, doses, Total, PRN, footnotes. Any drift
  is a hard fail (the doctor signs what they see).
- **All placeholders filled** — no leftover `{{...}}`. Specifically: doctor name + fax#, date, resident name +
  MRN, honorific/gender, fax-back number, total page count.
- **Fixed wording intact** — title, CA DSS regulatory paragraph, and the verbatim "ask" match the standard.
- **Correct intro variant** (ongoing vs takeover) for this resident.
- **Physician signature line** present at the end of the embedded summary.
- **Fax-back number** is present and was confirmed by a human (or is clearly flagged as needing confirmation).
- **Page count** matches the actual document length.

## Output
- The corrected `.docx`.
- An issue list `{type, location, what, needs_human}` and a verdict: ready for the human gate, or send back to
  `generate-fax-letter`.
