# Golden-20 Candidate Run

This directory contains synthetic/de-identified prompts for running the local
`generate-dosage-summary` skill over the 20 golden cases.

## How to run

For each file in `prompts/`, run the task in a local Claude Code/Sonnet session
with access to `/Users/kunsu/github/happyjourneyliving/medication-record`.
Save one JSON output per prompt in `outputs/<case-id>.json`.

## Score

```bash
python3 /Users/kunsu/github/happyjourneyliving/medication-record/scripts/eval_medrec.py --candidate-dir /Users/kunsu/github/happyjourneyliving/medication-record/evals/candidate-runs/golden-20/outputs
```

The scoring command exits nonzero if production thresholds fail.
