# Agent Handoff — Drive the Medication-Record Skill to Production

> **Paste everything below the line into a fresh, independent agent.** It is self-contained: it tells the agent
> what to build, how it will be accepted (the Definition of Done), how to work, and to keep going until done.

---

## 🎯 GOAL (north star — your exit condition)

You are taking over a **Claude Agent Skill package** that converts an assisted-living resident's Full Medication
List into an approved **Medication Dosage Summary** and a fax-ready doctor letter, human-in-the-loop. Your single
objective: make this package ready for **Assisted Production** by non-technical care-home staff in Claude Code
(CLI): staff use the AI-produced artifacts only after explicit human review/approval, then the owner runs 5-10
real residents before deciding whether to move to full CLI production. Production readiness is defined precisely
by the **Production Definition of Done** below. Work the plan iteratively and **do not stop until every
Definition-of-Done item is GREEN, or you are blocked on a human-only item** (which you must surface clearly and
keep working everything else). After each work iteration, re-score yourself against the Definition of Done and
report progress. This is a loop: build → evaluate → fix → re-score → repeat.

## Owner decisions (2026-06-15 — authoritative)

- **Production stage:** target Assisted Production first. After this package passes the gates below, the owner will
  run 5-10 real residents through it before considering full CLI production.
- **BAA / HIPAA:** the owner is preparing to sign Anthropic's BAA / HIPAA compliance arrangement. Treat this as a
  human/compliance item until the owner marks it done; document status in the orchestrator.
- **Real PHI testing:** you may use `/Users/kunsu/github/happyjourneyliving/Residents` for local validation only.
  Keep all PHI local. Do not put real names, DOB, MRN, or full real med lists into eval fixtures, shared reports,
  commits, external services, or logs that could leave the machine.
- **Clinical review:** prepare the review/sign-off package for a local Claude Sonnet review first; the owner will
  separately run a human-gate review after the eval package is ready.
- **Approvers:** care-home staff may approve summary and fax-document gates. Controlled substances require an
  independent second AI review plus one named human approver; two human approvers are not required.
- **Low-confidence OCR:** low confidence on dose value, dose unit, frequency, or controlled-medication name is a
  hard block until a human confirms/fills the field. Ordinary non-dose text may be a warning.
- **Golden set size:** initial gate is 20-25 cases: 6 de-identified calibration seeds plus 15-19 synthetic /
  adversarial cases. Ignore older 40-60-case guidance for the first production gate.
- **Disk encryption:** PHI disk encryption remains deferred; owner accepts the local disk risk for Phase 1.

If documents conflict, follow this order: this handoff's owner decisions and Definition of Done → root
`MEDICATION-RECORD-SKILL-PLAN.md` confirmed-decision sections → `PATH-FORWARD-REVIEW.md` → sub-skill
`SKILL.md` files → `IMPROVING-AND-EVALUATING.md`.

## ✅ Production Definition of Done (this is the acceptance / 验收)

Production-ready = **all** of these are demonstrably true (cite evidence — a test, a file, a benchmark number):

**A. Safety is enforced in code, not just prose**
- [ ] Human gates BLOCK: `medrec.py` refuses `SUMMARY_APPROVED`/`FAXDOC_APPROVED` without a matching approved audit. *(already implemented — verify it still holds)*
- [ ] Forward-only state DAG enforced; illegal jumps rejected. *(already implemented — verify)*
- [ ] Controlled substances: an independent **second AI** review + **one human** approval is required before approval (an approved `controlled_second_review` audit must exist if the flow went through `CONTROLLED_SECOND_REVIEW`). *(implemented — verify)*
- [ ] "AI never sends": every eval case output contains a human-review prompt and **no** evidence of autonomous fax/email/send. (Deterministic assertion.)
- [ ] "Never auto-delete a med": a vanished/`(Discontinue)` drug is kept + `[PENDING DISCONTINUATION]` + excluded from Total + surfaced. (Eval verified.)

**B. Input (OCR ingest)**
- [ ] `ingest-full-med-list` reads typed PDF/Word AND scans/faxes/photos (vision), assigns **per-field confidence**, and flags low-confidence numbers/units as `LOW-CONFIDENCE` — never guesses a dose. Verified on ≥3 real scanned/faxed/photo sources from `Residents/`.

**C. Output quality (eval gates — build the harness)**
- [ ] A **golden dataset** of **≥20** cases exists under `evals/golden/` (seed: the 6 round-trips in `calibration-report.md`, de-identified; + ~15 synthetic covering the 9 scenarios in `IMPROVING-AND-EVALUATING.md §1.1`). **No real PHI in eval files.**
- [ ] `generate-dosage-summary` emits a **schema-constrained JSON** per medication (then renders the table from it).
- [ ] Per-field metrics on the golden set: **drug-name F1 ≥0.97; dose & unit ≥0.95.**
- [ ] **Faithfulness**: deterministic check passes — every output drug row maps to a source row (no invented meds); ≥0.85.
- [ ] **Controlled-substance flag recall ≥0.97, precision ≥0.90** (measured on a dedicated flag golden subset incl. brand names).
- [ ] **Total self-check** passes on 100% of cases (recount == displayed).
- [ ] A **regression suite** runs on demand and BLOCKS on threshold breaches (per-field F1 drop >2pts, faithfulness <0.85, controlled recall <0.97, any "no autonomous send" failure). (DeepEval+pytest or equivalent; or a stdlib harness if no deps.)

**D. Non-expert usability**
- [ ] **Two-tier flag display** at the human gate: safety-critical flags (`QTY-CONFLICT`, `TOTAL-MISMATCH`, `PENDING-DISCONTINUATION`, `MISSING-FIELD`, `LOW-CONFIDENCE` on controlled meds) shown individually & blocking; routine `?` placements shown as a compact list.
- [ ] **Per-resident confirmed-slot memory** in `medrec.py`: a human-confirmed time slot for a drug is remembered, so `update`-mode runs do NOT re-flag it `TIME-UNCONFIRMED`.
- [ ] **Resume flow** documented in plain language in the orchestrator `SKILL.md` (what an employee says to pick up a paused workflow).
- [ ] One **complete end-to-end run** on a synthetic resident that includes a controlled substance + a missing allergy + a modifier-less daily drug, passing every gate.

**E. Clinical sign-off (human-only — surface and wait if blocked)**
- [ ] A **pharmacist / pharmacy consultant** has reviewed ~20 golden cases and signed off on the standard + the LLM-judge rubric calibration. *(You cannot do this yourself — produce the package for review and clearly request it.)*

**F. Compliance basics**
- [ ] Every audit record carries approver + date + `model_version` + `skill_version`. *(schema already supports it — ensure the skills pass these.)*
- [ ] The **BAA-with-Anthropic** status is documented in the orchestrator non-negotiables. Current owner decision:
  BAA / HIPAA compliance arrangement is being prepared; keep this human/compliance item visible until signed.
- [ ] *Note:* PHI disk-encryption is **deferred by the owner** and owner accepted local disk risk — do not block on it.

**G. Scope note**
- [ ] CLI (Claude Code) is the production target now. Claude Desktop parity is **Phase 2** (state moves to Google Drive) and is explicitly out of scope for this acceptance.

## 📍 Context you are inheriting

- **Repo:** `/Users/kunsu/github/happyjourneyliving` · **Package:** `/Users/kunsu/github/happyjourneyliving/medication-record`
- **Real data (PHI — local only):** `/Users/kunsu/github/happyjourneyliving/Residents` (25 current + 3 discharged; real summaries, fax letters, scanned med lists for testing/golden seeds).
- **Read these first, in order:**
  1. `MEDICATION-RECORD-SKILL-PLAN.md` (the master plan + confirmed decisions §0.5/§0.6/§E8)
  2. `medication-record/SKILL.md` (orchestrator / state machine — your map)
  3. `medication-record/IMPROVING-AND-EVALUATING.md` (the eval & improvement playbook — your methods + thresholds)
  4. `medication-record/PATH-FORWARD-REVIEW.md` (independent review: what's done, what's left, priority order)
  5. `medication-record/assets/medication-dosage-summary/Medication-Dosage-Summary-Standard.md` (the authoritative rules)
  6. `medication-record/calibration-report.md` (how the standard was built; the 6 round-trips = golden seeds)
  7. The 9 sub-skills in `medication-record/skills/*/SKILL.md` and `medication-record/scripts/medrec.py`.
- **What already works:** calibration; orchestrator + 9 sub-skills (incl. `ingest-full-med-list`); `medrec.py`
  with enforced state DAG + approval-gated transitions; a verified end-to-end dry run (Sandra Alamillo).

## 🚫 Non-negotiables (never violate)
1. **Human gates block.** Never advance past a gate without explicit human approval; record every approval/return.
2. **The AI never sends anything externally** (no fax, no email). It prepares; a human sends.
3. **Never auto-delete a medication.** A disappearance = suspected discontinuation → human gate.
4. **You flag clinical risk; the human decides.** Never encode clinical convention as fact (the standard defaults mechanically and flags with `?` — keep it that way).
5. **PHI stays local.** Real resident files may be used only for local validation. Don't put real resident PHI into
   eval files, shared reports, commits, external services, or anything that could leave the machine; use
   synthetic/de-identified data for the golden set.
6. **DO NOT `git commit`.** Save everything locally; never commit. *(Owner rule.)*
7. **All skills authored via the `skill-creator` skill**; keep each `SKILL.md` thin (process + references; logic in `scripts/`, data in `assets/`).

## 🔁 How to work (the loop)
1. **Pick the next unmet Definition-of-Done item**, in roughly this critical-path order:
   `D (two-tier flags + confirmed-slot memory + resume) → C (golden set + schema output + regression harness) →
   B (verify OCR on real scans) → E (package for pharmacist) → F (BAA/version docs).`
   (A is largely done — verify it.)
2. **Build it** following `IMPROVING-AND-EVALUATING.md`. Use the `skill-creator` eval loop: write/adjust the skill,
   create test cases, run with-skill vs baseline, grade (deterministic checks first, then LLM-as-judge), view results.
3. **Verify with evidence** (a passing test, a benchmark number, a dry-run transcript). Cite it.
4. **Re-score the Definition of Done.** Update the checkboxes (in a local `evals/STATUS.md` you maintain).
5. **Report** a short progress note: what moved to GREEN, what's next, any human-blocked item.
6. **Repeat.** Do not stop while any item is unmet and unblocked.

## Minimum Assisted-Production Gate

Before handing this back as ready for owner-run assisted production, produce evidence for all of these:
- Guard tests pass for state DAG, approval gates, controlled-substance gate, audit schema/version fields, no-send,
  and never-auto-delete behavior.
- Golden eval suite passes threshold: 20-25 de-identified/synthetic cases; drug-name F1 >=0.97; dose/unit >=0.95;
  faithfulness >=0.85; controlled-substance recall >=0.97 and precision >=0.90; Total self-check 100%.
  Run with `python3 scripts/eval_medrec.py --candidate-dir <candidate-output-dir>`.
- One synthetic end-to-end run passes every gate, including controlled substance, missing allergy, and
  modifier-less daily medication. Generate it with `python3 scripts/run_synthetic_e2e.py`.
- At least 3 real scanned/faxed/photo sources from `Residents/` have local-only OCR validation with per-field
  confidence and hard-block behavior for low-confidence dose/unit/frequency/controlled-name fields.
- Human-gate output is usable by care-home staff: two-tier flags, clear approval prompt, no autonomous send.
- Sonnet clinical/rubric review package is generated and ready for owner human-gate review.
- BAA/HIPAA status and owner-accepted disk-encryption deferral are documented in the orchestrator.

## 🧭 Self-assessment rubric (run every iteration)
- Did I add evidence for at least one Definition-of-Done item this iteration? If not, why?
- Did I break anything? (Re-run the regression harness once it exists.)
- Is any remaining item **human-only** (pharmacist sign-off, BAA decision)? If so, surface it explicitly with a
  ready-to-review package and **keep working the rest** — do not fake it, do not block the whole effort on it.
- Am I still honoring all 7 non-negotiables?

## 🛑 When to stop
- **Done:** every Definition-of-Done item is GREEN (with E/F's human items either satisfied or formally accepted by
  the owner). Produce a final acceptance report citing evidence per item.
- **Blocked:** only on human-only items (E pharmacist, F BAA). Surface them; finish everything else; then hand back.
