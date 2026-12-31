---
name: analyze-results
description: >-
  Analyses runs with paired tests, confidence intervals, noise floor and error slices, updates the
  leaderboard, records a verdict. Use to analyze results, compare runs, or test significance.
license: MIT
metadata:
  phase: analyze
  version: 1.0.0
  inputs: experiments/E-NNN.md with run ids, ledger.jsonl, per-item score files
  outputs: Results section of the card, leaderboard.md
  next: analyze-learnings
  sources: https://arxiv.org/abs/2411.00640, https://www.anthropic.com/research/statistical-approach-to-model-evals, https://arxiv.org/abs/1709.06560
  verified: "2026-12-30"
---

# Analyze results

Decide what the runs actually show, with uncertainty, against the decision rule written before the
runs. The numbers come from scripts, not from reading logs by eye.

## When to use / when not
- Use: after an experiment's runs are logged; when someone asks whether a difference is real.
- Not: deciding what to do next (analyze-learnings), or a hostile review of a claim (verify-research-rigor).

## Procedure
1. **Collect.** `python3 ../experiment-run/scripts/ledger.py show R-NNNN` for each run and the
   control; confirm every planned arm × seed is there and note failed or killed runs.
2. **Paired, per-item comparison** on the primary metric (same items, both arms):
   `python3 scripts/stats.py paired control_scores.csv treatment_scores.csv [--clusters clusters.csv]`
   gives the mean difference, SE, 95% CI and a permutation p-value. Cluster when items come in groups
   (passages, users, repos); naive SEs can be several times too small. Which test when:
   [references/stats-cookbook.md](references/stats-cookbook.md).
3. **Across seeds:** `python3 scripts/stats.py seeds "a1,a2,a3" "b1,b2,b3"` (Welch). Compare the effect
   with the noise floor and the MDE in eval-protocol.md: an effect below the MDE is not evidence.
4. **Guardrails and diagnostics.** Check each guardrail with its CI, not only its mean; look at loss
   curves and diagnostics for signs the comparison is unfair (one arm undertrained, diverged, or tuned
   more).
5. **Slices and errors.** Break the primary metric down by the slices that matter (data source, length,
   class, difficulty). Read 10–20 failures of the new arm that the old arm got right, and the reverse.
   Delegate to the `results-analyst` agent where available (≤ 30-line summary back).
6. **Verdict.** Apply the card's decision rule literally: confirmed, refuted, or inconclusive. Do not
   redefine success after seeing the data; if the rule turns out to be wrong, say so as a deviation.
7. **Write the card's Results** (append only): runs, verdict, observed vs predicted with CIs and p,
   surprises, deviations. Update the hypothesis status in `hypotheses.md`.
8. **Leaderboard:** `python3 ../experiment-run/scripts/ledger.py leaderboard --write`, then
   `ledger.py status` and put the best run and state in status.md.

## Rules
- Report effect sizes with 95% CIs. A p-value alone, or a single seed, is never a result.
- Report every primary metric, not only the global score; report failed runs.
- Multiple comparisons: when testing many arms or slices, say how many and treat isolated p≈0.04
  results as hypotheses, not findings.
- A big surprise is first a bug hypothesis. Check the pipeline before believing it.

## Definition of done
- [ ] Paired and seed-level stats computed with the scripts; outputs pasted on the card
- [ ] Verdict follows the preregistered decision rule; deviations stated
- [ ] Slices and failure examples reviewed; surprises listed
- [ ] `leaderboard.md` and status.md updated; `check-card` passes
