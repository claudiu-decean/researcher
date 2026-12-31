---
name: frame-eval-protocol
description: >-
  Builds a trustworthy eval: splits, locked test set, leakage checks, baselines, noise floor, judge
  calibration. Use before the first experiment or when the eval is in doubt.
license: MIT
metadata:
  phase: frame
  version: 1.0.0
  inputs: approved metrics.json, data, code repo
  outputs: eval-protocol.md, baseline and noise-floor runs in ledger.jsonl, .frozen.json
  next: survey-literature
  sources: https://arxiv.org/abs/2411.00640, https://arxiv.org/abs/2207.07048, https://arxiv.org/abs/2103.03098, https://arxiv.org/abs/2306.05685
  verified: "2026-12-30"
---

# Evaluation protocol

No experiment is worth more than its evaluation. This phase fixes the data splits, proves the eval has
no leaks, measures the baseline, and measures how much results move by chance (the noise floor), so
later gains can be told apart from noise.

## When to use / when not
- Use: once per study, after metrics are approved; again if the eval is found to be broken.
- Not: judging whether one result is significant (analyze-results).

## Procedure
1. **Splits.** Define train / dev / **locked test**. The split rule must match deployment (by time,
   user, document or source when those can leak; random only if items are independent). Record source,
   version or hash, and size per split in `eval-protocol.md`. Experiments use dev only.
2. **Leakage checks** (record each result): exact and near-duplicate overlap between train and
   dev/test, temporal leakage, entity overlap, features unavailable at prediction time, and benchmark
   contamination of pretrained models. Details: [references/eval-pitfalls.md](references/eval-pitfalls.md).
3. **Eval harness.** One command that runs a model/config on a split and writes the metrics JSON plus
   per-item scores (`id,score` per line) for paired tests. Commit it; record the commit. Test it on a
   trivial model (constant/random predictor) to confirm the metric behaves as expected.
4. **Judges.** For LLM-as-judge or rubric metrics: fix the judge model and prompt, label ≥ 50 items by
   hand, and report agreement (accuracy or Cohen's κ). Below 0.8 agreement, fix the rubric first.
5. **Baselines.** Run the simplest sensible baseline (B0) and log it as run 0:
   `python3 ../experiment-run/scripts/ledger.py log --experiment baseline --tag baseline …`.
   Plan the strongest known baseline (B1) after the survey.
6. **Noise floor.** Rerun the baseline with 3–5 seeds (or resampled eval items for deterministic
   systems) and log them with `--experiment noise-floor`. Then
   `python3 ../analyze-results/scripts/stats.py mde --values "<scores>" --n <seeds>` and write the
   minimum detectable effect and the seeds-per-experiment rule in `eval-protocol.md`. If the MDE is
   larger than the gains you hope for, add eval items or seeds before going on.
7. **Finalise the spec.** Put the measured baseline values into `metrics.json` (`check-spec`, then
   `ledger.py rescore`), fill the protocol's decision rules, and freeze:
   `python3 ../research-workflow/scripts/study.py freeze --study <study>`.

## Rules
- The test split is never used for choices. Only verify-reproducibility evaluates on it, and the
  ledger refuses a second look without a recorded reason.
- Every number on the leaderboard comes from the same harness commit and the same dev split.
- Use per-item paired comparisons and clustered standard errors when items come in groups (passages,
  users, repos); see analyze-results.

## Definition of done
- [ ] `eval-protocol.md` complete: splits, leakage results, harness command and commit, judge agreement
- [ ] Baseline run and ≥ 3 noise-floor runs in the ledger; MDE recorded
- [ ] `metrics.json` baselines are measured values; `ledger.py check-spec` passes
- [ ] `study.py freeze` done; gate row in status.md; phase set to "Survey"
