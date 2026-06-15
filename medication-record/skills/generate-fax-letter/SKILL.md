---
name: generate-fax-letter
description: >-
  Produce a fax-ready Word letter to a resident's physician asking them to review and sign the approved
  Medication Dosage Summary. Use after a summary is approved, at the FAXDOC_DRAFT step of the medication-record
  workflow, or whenever someone needs the doctor-review fax letter for a resident. Output is a .docx (built with
  the docx skill) — the AI never sends it; a human faxes it after approval. PHI throughout.
---

# Generate Fax Letter

Build the **fax-ready Word document** to the resident's doctor. It is a single file: cover letter (page 1) +
the **approved** Medication Dosage Summary embedded (page 2+) + a physician signature line.

## Read these first
- **Standard:** `assets/doctor-fax-letter/Doctor-Fax-Letter-Standard.md`
- **Template:** `assets/doctor-fax-letter/Doctor-Fax-Letter-Template.md`
- The **approved** dosage summary (must be `SUMMARY_APPROVED` — never fax an unapproved summary).

## Inputs
- Approved dosage summary (header + routine + Total + PRN + footnotes).
- Recipient **doctor name + fax number**. If unknown → Human Gate (don't guess).
- Resident honorific/gender (`Mr./Ms.`, `he/she`) — derive from the record; if unknown → Human Gate.

## Process
1. Fill the template's fixed constants from the standard (title, Sally Su / Administrator, Happy Journey / Valley
   Pines, the CA DSS regulatory paragraph, the verbatim "ask", the closing).
2. Fill placeholders: doctor name + fax#, date, resident name + MRN, honorific/gender.
3. **Intro variant**: use the *ongoing-resident* wording by default; only use the "recently assumed management"
   wording for a genuine takeover (standard §3.5).
4. **Fax-back number**: this is a **Human-confirmed field** (no reliable pattern — standard §2 note). Pre-fill the
   most recent known value `408-779-9028` as a suggestion and flag it for the human to confirm/override.
5. Embed the approved summary (page 2+) and append the physician signature line.
6. **Render to .docx** using the **docx skill**.

## Output (Phase 1)
- The `.docx` saved locally, named `To Dr. <Doctor> - <Resident> Full Med List <YYYY-MM-DD>.docx`.
- A **"pending Drive action"** note: upload this file to the resident's `Fax Out/` folder (Drive write-back is
  Phase 2). Do not attempt to send/fax — hand off to `verify-fax-letter`, then the human gate, then a human faxes it.
- Flag the fax-back number as needing human confirmation.
