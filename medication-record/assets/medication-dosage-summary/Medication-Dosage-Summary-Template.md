# Medication Dosage Summary — Template

> Fill-in skeleton. Follow `Medication-Dosage-Summary-Standard.md` for every rule.
> `{{...}}` = placeholder. Remove unused optional sections. PHI — handle accordingly.

---

MEDICATION DOSAGE SUMMARY - {{resident_full_legal_name}}

DOB: {{m/d/yyyy}}        MRN #: {{mrn_or_medicare_or_ssn}}
ALLERGIES: {{allergies_or__No Known Allergies__after Human Gate}}

### Routine Medications

<!-- One row per medication. Cell = qty per dose (e.g. 1, 0.5, 2) or a route word
     (Inhaler 2 puffs / Eye drop / Patch* / Insulin / per scale). Empty slot = blank.
     See Medication-Dosage-Summary-Standard.md §2 for how to fill each cell. -->

| MEDICATION NAME | AM | NN | PM | BT |
|---|:--:|:--:|:--:|:--:|
| {{name strength instructions}} | {{am}} | {{nn}} | {{pm}} | {{bt}} |
| **Total** | {{am_total}} | {{nn_total}} | {{pm_total}} | {{bt_total}} |

<!-- Total = sum of numeric oral counts per column; non-numeric excluded.
     Asterisked extras shown as: 3 (+1* before breakfast). Empty column = 0. -->

### PRN Medications & Instructions — {{resident_full_legal_name}}

| MEDICATION NAME | INSTRUCTIONS |
|---|---|
| {{prn_name}} | {{verbatim instruction, e.g. Take 1 tab every 4 hours as needed for pain}} |

<!-- If none: replace the table with the single line:
     {{resident_full_legal_name}} has No Current PRN Medications. -->

### Footnotes

- `*` {{meaning — e.g. 1 tab taken before breakfast / every other day / weekly (Sun) / crushed}}
- `**` {{second distinct meaning, if used}}
- {{free clinical note, e.g. Takes medications crushed for easier swallowing}}
