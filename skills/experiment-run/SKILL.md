---
name: experiment-run
description: >-
  Runs experiment cards and sweeps, logging every run. Use to run training or
  evals. Not for final reproduction (use verify-reproducibility).
license: MIT
metadata:
  phase: experiment
  version: 1.1.0
  inputs: experiments/E-NNN.md (planned card), code repo, frozen metrics.json
  outputs: ledger.jsonl records, per-item score files, artifacts in the code repo
  next: analyze-results
  sources: https://karpathy.github.io/2019/04/25/recipe/, https://cs231n.github.io/neural-networks-3/, https://mlflow.org/docs/latest/ml/tracking/, https://docs.wandb.ai/models/track/config
  verified: "2027-01-01"
---

# Experiment run

Execute the card exactly as written and record everything, so any run can be reproduced from its
ledger record alone.

## When to use / when not
- Use: running the arms and seeds of a planned card, the baseline, or noise-floor reruns.
- Not: the final clean-checkout rerun and the locked test set (verify-reproducibility).

## Procedure
1. **Preflight.** `python3 scripts/ledger.py check-spec` (the frozen inputs are intact) and
   `check-card E-NNN.md` (the card is complete). Commit the code you will run; a dirty tree is
   recorded as `git_dirty: true` and weakens the result.
2. **Smoke test.** Run the card's tiny version end to end (a few steps, a few eval items) and
   confirm the metric file is written. If the run trains weights, also do the training checks in
   [references/training-checks.md](references/training-checks.md), in order: loss at init, samples that
   do not mix, overfitting a few samples until every loss term reaches its floor, and more. Skip them
   if nothing is trained. Fix the pipeline before spending budget. Log smoke and harness checks with `--tag smoke`
   (or `harness-check`): they are kept but never ranked.
3. **Run** each arm × seed with the card's fixed budget (steps, tokens, wall clock). Write per-run
   outputs (metrics JSON, per-item scores `id,score`, config) under the code repo's run folder.
   Watch the abort rule: stop a run that diverges (NaN, loss explosion) or is clearly behind
   (e.g. below baseline − MDE at 20% of the budget) and log it as `KILLED` with the reason.
4. **Log every run** (FINISHED, FAILED, KILLED) right after it ends, from the code repo:
   ```
   python3 scripts/ledger.py log --experiment E-NNN --hypothesis H-NNN --parent R-NNNN \
     --metrics-file runs/x/metrics.json --params-file runs/x/config.json --seeds 0,1,2 \
     --data-version <hash> --gpu-hours 0.4 --artifact runs/x/ --tag <arm> --note "<one line>"
   ```
   Seeds can be one record with list values (`--metric acc=0.81,0.80,0.82`) or one record per seed;
   prefer one record per arm with per-seed lists, so the leaderboard shows mean ± CI. The printed
   score tells you at once whether the run is DQ. Field schema and MLflow/W&B mapping:
   [references/run-record.md](references/run-record.md).
5. **Update the card** status to `ran` and list the run ids under Results (analysis comes next).
6. **Leaderboard:** `python3 scripts/ledger.py leaderboard --write`.

## Rules
- Never change the card's design mid-experiment. If you must (a bug, a budget overrun), stop, record a
  deviation on the card, and rerun what the bug touched.
- Never delete or edit ledger lines. A mistaken record is corrected by a new record plus a note.
- Same harness commit and dev split for every arm; never evaluate on the test split here.
- Use the budget the card states; equal budgets across arms unless budget is the scientific variable.

## Definition of done
- [ ] Smoke test passed before the full runs; training checks too if weights are trained, outcome on the card
- [ ] Every arm × seed is in the ledger (including failed/killed runs, with reasons)
- [ ] Per-item score files saved for paired analysis
- [ ] Card lists the run ids; `leaderboard.md` regenerated
