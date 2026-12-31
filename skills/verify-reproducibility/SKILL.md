---
name: verify-reproducibility
description: >-
  Reruns the best run from a clean checkout with fresh seeds, then scores the locked test set once.
  Use to reproduce a result, confirm on test, or verify a study.
license: MIT
metadata:
  phase: verify
  version: 1.0.0
  inputs: best dev run (after a passing rigor review), its ledger record, the code repo
  outputs: rerun and test-split records in the ledger, reproduction notes in the best run's card
  next: report-research
  sources: https://neurips.cc/public/guides/PaperChecklist, https://arxiv.org/abs/2103.03098
  verified: "2026-12-30"
---

# Reproducibility and locked-test verification

A result counts when someone else could get it again, and when it holds on data that played no part in
choosing it. This skill does both, in that order.

## When to use / when not
- Use: after verify-research-rigor passed on the best dev run; before the report.
- Not: ordinary experiment runs (experiment-run).

## Procedure
1. **Preconditions.** `ledger.py status` says `verify` and the last review event for the best run is
   `pass`. If not, stop and run verify-research-rigor first.
2. **Clean rerun on dev.** In a fresh clone or worktree at the best run's `git_commit`, with a fresh
   environment from the recorded `env`, run the exact reproduction command with **new seeds**. Log it with `--tag repro` and the best
   run as parent (reruns are never ranked, so the best run keeps its review and test links):
   `ledger.py log --experiment <same E-NNN> --parent <best R-id> --tag repro …`.
   It reproduces if its dev score is within the best run's CI (or within the noise floor). If not,
   record the gap, find the cause (environment, data version, nondeterminism), and do not go on.
3. **Locked test, once.** Evaluate the reproduced configuration on the test split and log it:
   `ledger.py log --split test --verifies <best R-id> --experiment <same E-NNN> …`.
   The ledger refuses a second test run unless `--allow-retest "reason"` is given; a retest is
   reported in the final report.
4. **Read the outcome** with `ledger.py status`: `done` when the test run meets every target with no
   guardrail breach. If the test score falls short, the dev result was optimistic: record it as a
   learning (analyze-learnings) and continue the loop or escalate; never tune on the test result.
5. **Write the reproduction notes** on the best run's card (append): command, commit, environment,
   dev rerun vs original, test result, any differences.

## Rules
- Never select, tune or debug on the test split. The test run is a measurement, not a step in the search.
- Use the same harness commit as the dev runs.
- A study with no clean rerun is reported as "not reproduced", whatever the test score.

## Definition of done
- [ ] Clean-checkout rerun logged and within the CI / noise floor of the original
- [ ] Exactly one test-split run (or recorded retest reasons) logged with `--verifies`
- [ ] `ledger.py status` checked; result recorded on the card and in status.md
