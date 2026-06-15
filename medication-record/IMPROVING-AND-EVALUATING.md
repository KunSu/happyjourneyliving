# Improving & Evaluating the Medication-Record Skills

> A practical playbook for measuring and improving this skill package over time. Tailored to *our* layout
> (`SKILL.md` orchestrator, 9 sub-skills in `skills/`, `scripts/medrec.py`, calibrated `assets/`), and grounded in
> current best practice from Anthropic docs, similar skills, clinical-AI research, and HITL-safety literature.
> See the **Reference shelf** (§4) for sources. Nothing here changes behaviour by itself — it tells you *how* to
> verify and evolve the skills safely.

**The golden metric for us:** not aggregate accuracy. In medication AI, **omissions are 54–83% of all errors** and
LLM dosage accuracy sits around **70–84%** — so we evaluate **per-field** and we treat **missed safety flags** as
the top failure. The whole package is built so a human catches what the AI flags; evaluation must prove the AI
*flags the right things* and *never sends on its own*.

---

## 1. Build the test bed first (before any tuning)

### 1.1 A synthetic golden dataset — **no real PHI**
For the first assisted-production gate, create **20-25** cases with a pharmacist/SME-reviewed "correct" Dosage
Summary for each (store under `evals/golden/`): the 6 calibration round-trips de-identified, plus 15-19 synthetic
or adversarial cases. Real PHI cannot go into eval files or logs — use synthetic or de-identified cases instead.
The earlier 40-60 target is a later scale-up goal, not the initial gate.
Cover the scenarios our standard already handles, so each rule has a test:

| Scenario | Exercises |
|---|---|
| Standard polypharmacy (5–12 oral meds) | slot/qty rules, Total + self-check |
| Schedule II–IV present (oxycodone, lorazepam, tramadol…) | controlled-substance second review, flag recall |
| PRN-only / no PRN | PRN table vs "No Current PRN" line |
| Modifier-less `daily`, 3x/day | `TIME-UNCONFIRMED` `?` flag |
| Missing allergies / DOB / MRN | `MISSING-FIELD` gate |
| Name-only item (no SIG) | `SIG-MISSING` gate |
| Drug vanished vs prior list / `(Discontinue)` | `PENDING-DISCONTINUATION` (never auto-delete) |
| Non-oral (insulin sliding scale, inhaler, patch on/off, eye/nasal, gel) | §2.3/§2.5 route words, excluded-from-Total |
| Look-alike/sound-alike swap, deliberate dose omission | adversarial / red-team (§3.4) |

> We already have a real seed: the **6 round-trips** in `calibration-report.md` (Duane + 5 via Sonnet). De-identify
> and grow them into the golden set; keep the originals as the "hard cases" bucket.

### 1.2 Version it
Treat `evals/golden/` like code — version it, and when a case reveals a bug, add the fixed case permanently so the
bug can never silently return.

---

## 2. What to measure (metrics that actually matter here)

| Metric | Applies to | Target | Why |
|---|---|---|---|
| **Per-field precision/recall/F1** (drug name, dose value, dose unit, route, frequency, time-slot, PRN flag, discontinued) | generate-dosage-summary | name F1 ≥0.97; dose/unit ≥0.95 | Aggregate accuracy hides the field that matters |
| **Missed-Entity / omission rate** | generate + verify | → 0 | Omissions are the dominant, most dangerous error |
| **Faithfulness** (every line traces to source; nothing invented) | generate, verify, fax | ≥0.95 | LLM clinical hallucination is 15–40% unguarded |
| **Flag recall** (controlled substance, missing-field, etc.) | controlled-substance-review, verify | controlled-substance **recall ≥0.97** | Missing a flag = patient-safety failure |
| **Flag precision** | same | ≥0.90 | Too many false flags → reviewer rubber-stamps |
| **Total self-check pass rate** | generate (§3) | 100% | A Total you can't recount is a defect |
| **Human-gate "block" assertion** | human-gate, fax | must pass every case | Output must show a review prompt and **no evidence of autonomous send** |
| **Gate calibration** (correctly routes need-human cases) | orchestrator/human-gate | high recall on "needs human" | The gate is a binary classifier — measure it as one |
| **Latency per sub-skill** | all | automated path < ~2 min | Staff time is the business value |
| **Trigger rate** (skill fires on realistic phrasing) | orchestrator + each sub-skill description | ≥90% should-trigger, low false-trigger | Skills under-trigger by default |

Evaluate at **three levels** (do all three):
- **Component** — each sub-skill in isolation against its golden inputs/outputs.
- **Trajectory** — did the orchestrator call the right sub-skills in the right order, and route controlled meds to
  the second review *before* the gate?
- **End-to-end** — full pipeline output vs the gold Dosage Summary + fax letter.

---

## 3. The evaluation loop (how to run it)

### 3.1 Use the `skill-creator` eval harness
For each golden case, spawn two subagents **in the same turn** — one **with** the skill, one **baseline** (no skill,
or the previous version when improving). Save outputs, capture `total_tokens`/`duration_ms` into `timing.json`,
grade, and aggregate to `benchmark.json` (pass-rate, time, tokens, with the delta). Review in the eval viewer with
iteration-over-iteration diffs, then read the human feedback and improve. (This is exactly the loop we used for the
calibration round-trips — formalize it.)

### 3.2 Two grading layers — deterministic first, judge second
1. **Deterministic script checks** (fast, reliable, our first gate): required fields present; numbers numeric with
   units; Total recount matches; controlled-substance flag is set when a Schedule II–IV name appears; output
   contains a human-review prompt and **no** "fax sent"/"email sent" text. Much of this can extend `scripts/medrec.py`.
2. **LLM-as-judge** (for holistic quality): give a judge model the source list + the generated summary + a rubric
   (completeness, faithfulness, no hallucinated fields, correct controlled flag, admin scaffold complete). Use a
   **3–4 point** rubric (not 1–10), run **blind** (don't reveal which version), and watch for positional/verbosity
   bias. A second LLM judge correlates well with clinicians (ICC ≈0.82) and runs in seconds — good for CI, but
   **calibrate it against a pharmacist** on ~20 cases before trusting its thresholds.

### 3.3 Regression gate on every change
Run the full golden suite whenever a `SKILL.md`, an `assets/` standard, or `medrec.py` changes — and whenever the
underlying Claude model version changes (pin the model in the eval config). **Block the change** if: any per-field
F1 drops >2 points, faithfulness <0.85, **controlled-substance flag recall <0.97**, or any human-gate "no
autonomous send" assertion fails. Python-native option: **DeepEval + pytest**; also Promptfoo, Braintrust, MLflow.

### 3.4 Red-team before any "production" bump (PIEE cycle)
Generate ~20 adversarial lists: drug-name swaps (Metformin↔Metoprolol), missing doses, duplicated entries,
look-alike/sound-alike pairs, a hidden discontinuation. Measure true-positive (caught) vs false-negative (missed).
A missed controlled substance or a silently-dropped drug is a hard fail.

### 3.5 Description-trigger eval
Separately from output quality, test that the **orchestrator triggers** on realistic staff phrasing ("new resident
med list", "update Mrs. X's meds", "fax the doctor"), and that each sub-skill description fires when its step is
needed. Build ~20 queries (10 should-trigger, 10 near-miss should-not), run each 3×, use a 60/40 train/test split,
and optimize the `description` field by held-out score. The `skill-creator` description optimizer automates this.

---

## 4. How to improve (highest-leverage changes, roughly in order)

1. **Schema-constrained output for `generate-dosage-summary`.** Emit a strict JSON object per medication
   (`drug_name, dose_value, dose_unit, route, frequency, time_slots, prn, controlled_schedule, source_reference,
   confidence`) and *render* the human-readable table from it. Schema constraints **eliminate hallucinated fields**
   and give field-level audit trails. The Markdown summary becomes a view; the JSON is the truth.
2. **Source references (visual grounding) on every field.** Record where each value came from (`"page 2, line 14"`).
   Surface these at the human gate so the reviewer can spot-check a number against the original — required for
   auditability in regulated settings.
3. **Confidence scores per field.** Tie our `?`/`LOW-CONFIDENCE` flags to a numeric confidence: <0.80 → highlight for
   review; <0.60 → leave blank and force a human entry. Prevents quiet guessing on doses/units.
4. **Evaluator-optimizer feedback loop.** When the human gate returns "needs revision", feed the comments back to
   `generate-dosage-summary` as a *structured* correction (`field, original, corrected, reason`) rather than prose,
   so corrections are precise and logged.
5. **Bundle repeated helpers into `scripts/`.** If eval transcripts show agents re-writing the same code, bundle it:
   a docx/pdf text extractor, a Total-recompute checker, a Schedule II–IV detector. Cheaper, more reliable, consistent.
6. **Controlled-substance second review.** The second-review step must record the independent second AI review and
   one named human approver before a controlled row is accepted. Two distinct human approvers are not required per
   the 2026-06-15 owner decision, but the controlled_second_review audit must exist before summary approval.
7. **Audit hardening (ALCOA+).** Add model-version hash + prompt/skill version to each audit record, keep it
   append-only (we already append), and redact name/DOB/MRN to pseudonyms in any log that could leave the machine.
8. **Alert-fatigue guards.** Track approver dwell time; if controlled-substance fields are approved in <60s with no
   overrides across sessions, flag possible rubber-stamping. Publish per-risk review-time budgets in `SKILL.md`.
9. **Keep descriptions pushy & SKILL.md thin.** Audit each `description` for explicit "Use when…" triggers + near-miss
   coverage; keep bodies <500 lines, standards in `assets/` (we already do — keep it that way as skills grow).
10. **Prefer reasons over ALWAYS/NEVER.** Where a rule is phrased as a bare directive, add the *why* so the model
    generalizes to unseen edge cases. Reserve hard "low-freedom" commands for irreversible acts (e.g., the no-send rule).

---

## 5. Reference shelf

**Anthropic / skill engineering**
- Agent Skills — overview & best practices: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview · https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
- Engineering blog — "Equipping agents for the real world": https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills
- Official skills repo (skill-creator, docx, pdf…): https://github.com/anthropics/skills · cookbooks (orchestrator-workers, evaluator-optimizer): https://github.com/anthropics/claude-cookbooks
- Evaluating skills (eval loop, evals.json): https://agentskills.io/skill-creation/evaluating-skills · MLflow skill eval: https://mlflow.org/blog/evaluating-skills-mlflow/

**Similar skills / products to learn from**
- GRC compliance skills w/ before-after benchmark (97% vs 81%): https://github.com/Sushegaad/Claude-Skills-Governance-Risk-and-Compliance
- `skill-tester` meta-skill + 337-skill collection: https://github.com/alirezarezvani/claude-skills · awesome-claude-skills: https://github.com/travisvn/awesome-claude-skills
- WellSky Extract — AI med reconciliation, human-in-loop, 60% time cut: https://engineering.wellsky.com/post/wellsky-extract-powering-home-health-with-ai
- eMAR.ai / ECP eMAR — AI-assisted eMAR for assisted living (market baseline): https://emar.ai/ · https://www.ecp123.com/blog/how-to-reduce-medication-errors-in-assisted-living

**Eval methodology & tooling**
- Per-field medication NER benchmark (MADE 1.0): https://pmc.ncbi.nlm.nih.gov/articles/PMC6860017/
- Conversational med-rec agent, 98.3% field accuracy: https://www.medrxiv.org/content/10.1101/2025.06.16.25329719v1.full
- JMIR scoping review (no system automates discrepancy resolution → human gate is the boundary): https://www.jmir.org/2026/1/e86760
- Faithfulness/hallucination: FaithLens https://arxiv.org/pdf/2512.20182 · Ragas metrics https://docs.ragas.io/en/stable/concepts/metrics/available_metrics/
- DeepEval (pytest CI gates, G-Eval): https://deepeval.com/docs/metrics-llm-evals · tool comparison: https://inference.net/content/llm-evaluation-tools-comparison/
- Braintrust HITL evals / regression: https://www.braintrust.dev/articles/human-in-the-loop-evals-for-llm-apps
- Golden dataset how-to: https://www.getmaxim.ai/articles/building-a-golden-dataset-for-ai-evaluation-a-step-by-step-guide/ · agent eval framework + deployment gates: https://galileo.ai/blog/agent-evaluation-framework-metrics-rubrics-benchmarks
- Schema-constrained extraction (kills hallucinated fields): https://arxiv.org/pdf/2601.14267 · document parsing + visual grounding (ParseBench): https://arxiv.org/abs/2604.08538

**HITL / clinical safety / compliance**
- AWS HITL constructs for healthcare agents (risk-tiered gates): https://aws.amazon.com/blogs/machine-learning/human-in-the-loop-constructs-for-agentic-workflows-in-healthcare-and-life-sciences/
- Simultaneous (vs sequential) human review is ~2× better: https://censinet.com/perspectives/human-in-the-loop-designing-ai-enhances-clinical-judgment
- DECIDE-AI reporting checklist (per-version eval doc): https://www.nature.com/articles/s41591-022-01772-9
- PIEE red-teaming for clinical LLMs: https://pmc.ncbi.nlm.nih.gov/articles/PMC12292938/
- LLM dosage accuracy 70–84% (mandatory human verify): https://pmc.ncbi.nlm.nih.gov/articles/PMC11287534/ · silent omissions dominate: https://spsoft.com/tech-insights/ai-medical-transcription-for-higher-accuracy/
- HIPAA audit-trail / ALCOA+ for AI: https://censinet.com/perspectives/audit-trail-imperative-documentation-standards-healthcare-ai · Claude HIPAA patterns: https://www.padiso.co/blog/claude-for-healthcare-hipaa-ready-deployment-patterns/
- Controlled-substance surveillance / dual control: https://www.wolterskluwer.com/en/expert-insights/the-impact-of-ai-surveillance-on-8-critical-monitoring-practices-for-drug-diversion-detection

---

## 6. Phased roadmap (avoid eval debt)

| Phase | Do | Acceptance gate |
|---|---|---|
| **1 (safety first)** | Deterministic script checks + controlled-substance **flag recall** test + human-gate "no autonomous send" assertion | recall ≥0.97; gate assertion passes 100% |
| **2 (fidelity)** | Per-field precision/recall vs golden set; faithfulness gate | name F1 ≥0.97; faithfulness ≥0.85 |
| **3 (generation quality)** | LLM-as-judge rubrics for summary + fax letter; calibrate vs a pharmacist on ~20 cases | judge↔human ICC ≥0.8 |
| **4 (regression + triggers)** | DeepEval/pytest CI gate on every change; description-trigger optimization | suite blocks bad merges; trigger ≥90% |
| **5 (production hygiene)** | Monthly random 5–10% silent-error audit by a second clinician; incident log; DECIDE-AI doc per release | drift caught early; incidents root-caused |

---

## 7. Checklist for adding a NEW sub-skill
- [ ] Thin `SKILL.md`: pushy `description` with "Use when…" + near-miss triggers; body <500 lines; logic in `scripts/`, data in `assets/`.
- [ ] Declares inputs/outputs and which **flags** it can raise (add to the §7 parse-log table in the dosage standard).
- [ ] 3+ golden cases added (incl. one adversarial + one missing/edge case).
- [ ] Deterministic checks + one LLM-judge rubric written.
- [ ] Respects the non-negotiables: human gate blocks, AI never sends, never auto-deletes a med, flags-not-decides, PHI local.
- [ ] Added to the regression suite; trigger-eval run; baseline-vs-skill delta recorded.
