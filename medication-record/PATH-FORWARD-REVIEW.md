# Path-Forward Review — Independent Panel (2026-06-14)

> An independent 4-lens Sonnet review of the medication-record plan + built package
> (architecture/completeness · safety/compliance · eval/path-forward · skeptic/red-team).
> Verdict and prioritized punch list. Local only.

## Verdict — unanimous: **"Partly yes — credible path forward"**

All four reviewers agreed the **foundation is sound and genuinely better than a monolithic prompt**, and that there
is a clear, achievable path to a production-grade skill. None called it shippable to a real care home *today*.
Tally: **11 high · 17 medium · 7 low**.

**What's strong (all lenses):** correct single-responsibility decomposition; the state machine matches the plan;
`medrec.py` is a good design (atomic writes, single in-place graph store, append-only audit); the human-gate is a
real boundary; the standard is well-calibrated and *flags rather than guesses* clinical convention; the eval doc is
rigorous and correctly sequenced; the "AI never sends" rule is enforced at three layers.

**The #1 cross-cutting finding (3 of 4 lenses):** the safety boundaries were **prose conventions, not enforced in
code** — a context failure could skip a gate. → **CLOSED below.**

---

## Closed in this pass (medrec.py is now an enforcer, not just a logger)
- ✅ **Forward-only state DAG** — `state set` rejects illegal jumps (e.g. `SUMMARY_DRAFT → FAXDOC_APPROVED`).
- ✅ **Approval-gated transitions** — cannot reach `SUMMARY_APPROVED` / `FAXDOC_APPROVED` without a matching
  `decision=approved` audit record.
- ✅ **Controlled-substance gate** — `SUMMARY_APPROVED` is blocked if the workflow went through
  `CONTROLLED_SECOND_REVIEW` without an approved second-review record. *(2026-06-15 owner decision: the second
  reviewer is the independent AI + ONE human approval — two distinct human approvers are NOT required. The earlier
  dual-human-control enforcement was removed accordingly.)*
- ✅ **Audit schema hardened** — `second_approver`, `model_version`, `skill_version` fields added.
- ✅ **`--force` recovery escape** (logged as `[FORCED]`) + `ARCHIVED` state + `audit list`.
All verified with 8 passing guard tests.

---

## Remaining punch list (priority order)

### Owner decisions (2026-06-15)
- **Controlled substances**: independent AI second review + ONE human approval (no second human). ✅ applied.
- **OCR now in scope**: ✅ added `ingest-full-med-list` (per-field confidence + input-quality gate); state machine
  now `INTAKE → INGESTED → SUMMARY_DRAFT`. This closes HIGH #2 below.
- **PHI encryption deferred** by the owner — not enforcing FileVault/disk encryption for now (BAA + log
  minimization still advisable; revisit before real production).

### HIGH — remaining
1. **PHI / HIPAA (deferred encryption per owner).** Owner is preparing Anthropic BAA / HIPAA compliance. Until
   signed, keep the status visible as a human/compliance item and keep PHI local-only. Minimize PHI in logs. Disk
   encryption is intentionally skipped for Phase 1 and the owner accepted local disk risk.
2. ~~**Real-world input gap.**~~ ✅ **Done** — `ingest-full-med-list` reads scans/faxes/photos with per-field
   confidence and flags low-confidence numbers/units for human confirmation (the input-quality gate).
3. **Flag fatigue → rubber-stamping.** `TIME-UNCONFIRMED` `?` fires on ~50–70% of rows, which will train reviewers
   to click through. Fix: **two-tier flag display** at the gate — safety-critical (`QTY-CONFLICT`, `TOTAL-MISMATCH`,
   `PENDING-DISCONTINUATION`, `MISSING-FIELD`, low-confidence on controlled meds) shown individually and blocking;
   routine `?` placements shown as a compact list.
4. **Per-resident confirmed-slot memory.** Store each human-confirmed slot in the graph so **update runs suppress**
   `TIME-UNCONFIRMED` for drugs already confirmed — otherwise every monthly update re-flags the same 40 rows.
5. **Resume flow for non-technical staff.** A plain-language "say this to pick up where you left off" section in the
   orchestrator, since durability assumes session continuity an employee won't reason about.
6. **Clinical-advisory disclaimer.** Until a drug/interaction database is wired, the verify step's advisory must
   carry an explicit "AI advisory only — not verified against a drug database" banner.
7. **Eval realism.** Name a **pharmacist SME** to seed/calibrate (the LLM-judge plan is circular without one); cut
   the initial golden set from 40–60 to **20–25** (6 calibration round-trips + ~15 synthetic); implement the
   **schema-constrained JSON output** before measuring per-field accuracy; add a stdlib **faithfulness check**
   (output drug rows ⊆ source rows) for Phase 2.

### MEDIUM — before scale
- **File-path convention** (`paths(slug)` helper in `medrec.py`) so sub-skills hand off draft/verified/fax files
  deterministically instead of via "the working output".
- **Machine-readable controlled flag** in the workflow-state JSON (set by verify) so the orchestrator branches
  deterministically instead of parsing prose.
- **Doctor node** in the graph (`name, fax_number, last_confirmed_date`) as the source of truth for fax numbers →
  reduces fax-to-wrong-number risk; show last-confirmed number at the gate.
- **Brand-name synonym table** for controlled-substance detection (don't rely on generic names only).
- **`verify-fax-letter` comparison checklist** (names/strengths/doses/totals match — not whitespace).
- **Fax-sent confirmation gate** between `HUMAN_SENDS_FAX` and `PERSISTED` (record number + time).
- **Update-mode name normalization** (brand/strength/form) so the three-state diff isn't brittle.
- **`pending_actions` tracking** in the graph so deferred Drive uploads aren't an invisible queue.

### LOW
- `audit verify` precondition before `PERSISTED`; archive sub-flow polish; intake quality note in generate.

---

## Critical path to "better + shippable"
1. ✅ medrec enforcement guards (done).
2. PHI/BAA status documented + PHI log minimization (disk encryption is deferred and not a Phase 1 gate).
3. Input-quality gate for image/fax sources.
4. Two-tier flags + confirmed-slot memory (kills rubber-stamping).
5. Seed 20–25 golden cases + schema output + wire the regression gate.

Everything in `IMPROVING-AND-EVALUATING.md` still holds; this review sharpens *order* and *what blocks real use*.
