# Doctor Fax Letter — Template

> Fill-in letter. Follow `Doctor-Fax-Letter-Standard.md`. Output as **.docx** via the docx skill.
> `{{...}}` = placeholder. PHI — handle accordingly. The AI does NOT send this; a human faxes it after approval.

---

**NOTIFICATION TO PHYSICIAN OF MEDICATION USE BY RESIDENT**

```
TO
{{doctor_name}}                                  Fax#: {{doctor_fax_number}}
FROM
Sally Su, Administrator
DATE
{{date_M-D-YYYY}}
RESIDENT
{{resident_full_name}}                           MRN# {{resident_mrn}}
```

The Department of Social Services requires the primary care physician for each resident is aware of all
medications taken by that resident (this includes prescription and over-the-counter medications as well as
vitamins, minerals, and herbal medications).

Dear Dr. {{doctor_last_name}},

This is Sally Su from Happy Journey Senior Living. We have recently assumed management of Valley Pines Assisted
Living, where {{Mr_or_Ms}} {{resident_full_name}} resides.
<!-- ongoing-resident variant: "This is Sally Su from Happy Journey Senior Living at Valley Pines Assisted Living,
     where {{Mr_or_Ms}} {{resident_full_name}} resides." -->

To ensure compliance with California Title 22 medication requirements, we are reconciling {{Mr_or_Ms}}
{{resident_last_name}}'s medication records. Attached is a summary of the medications and dosages {{he_or_she}}
has been taking.

Please review the list and, if accurate, sign and date it for our records. If any changes are needed, please note
them on the list and return a signed copy or provide an updated, complete medication list. We will follow your
orders accordingly.

Thank you for your time and support.

Best regards, Sally Su

Please Fax Back to: {{fax_back_number}}
Total Page: ___{{total_pages}}____

---
<!-- PAGE BREAK — embedded approved Medication Dosage Summary below (per Medication-Dosage-Summary-Standard.md) -->

{{embedded_medication_dosage_summary}}

{{embedded_prn_table_or_no_prn_line}}

PHYSICIAN SIGNATURE:  _______________________________________   DATE:  ____________
