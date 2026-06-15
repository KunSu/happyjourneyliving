---
name: update-knowledge-graph
description: >-
  Record the outcome of a completed medication-record step into the resident knowledge graph and changelog —
  a new dosage-summary version, a doctor correspondence entry, a status change (discharge), and the audit trail.
  Use at the PERSISTED step of the medication-record workflow, after a human has approved (and, for fax letters,
  after a human has faxed). Phase 1 writes locally and emits a "pending Drive action" for the Drive upload. PHI throughout.
---

# Update Knowledge Graph

Make the durable record of what was approved, so future updates have history and audits have a trail.

All writes go through **`scripts/medrec.py`** (single JSON store — no separate build step overwrites these edits).

## What to record
1. **New dosage-summary version** (after `SUMMARY_APPROVED`):
   ```
   python3 scripts/medrec.py graph add-version --resident "<name>" --date <YYYY-MM-DD> \
       --approver "<who>" --file "<fileId or path>" --diff "<what changed and why>"
   ```
2. **Correspondence** (after a fax letter is approved and the human has faxed it):
   ```
   python3 scripts/medrec.py graph add-correspondence --resident "<name>" --date <YYYY-MM-DD> \
       --direction fax-out --doctor "<Dr. X>" --summary "<what was asked>" --version "<summary date/version>"
   ```
   Record `fax-in` the same way when a signed reply comes back.
3. **Status change** (discharge/archive): `graph upsert-resident --name "<name>" --status discharged`
   plus `changelog add --resident "<name>" --entry "discharged: <reason>"`.
4. The **audit record** for the approval was already written by `human-gate`; make sure it's present.

## Ordering & failure (transactional)
- **Phase 2**: write to Drive **first** (get the fileId), then record the version/correspondence in the graph.
  If either step fails, set state `PERSIST_FAILED` and surface it — never silently continue.
- **Phase 1 (now)**: write the graph/changelog locally, and emit a **"pending Drive action"** describing exactly
  what to upload and where (per plan §7.5):
  - newest summary → resident folder **root**, name `<Resident> - Medication Dosage Summary <YYYY-MM-DD>`;
  - previous summary → move into the `Medication Dosage Summary/` subfolder;
  - fax `.docx` → `Fax Out/`.
  These moves/uploads need Drive write access (Phase 2) — for now they are a checklist for a human/Phase-2 tool.

## Finish
On success set state `PERSISTED` then `DONE`:
```
python3 scripts/medrec.py state set --resident "<name>" --to PERSISTED
python3 scripts/medrec.py state set --resident "<name>" --to DONE
```
