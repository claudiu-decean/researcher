---
name: verify-research-rigor
description: >-
  Adversarial review of a research claim: leakage, dev overfitting, cherry-picking, p-hacking, weak
  baselines, metric gaming, bugs. Use before claiming a target is met, or to sanity check a result.
license: MIT
metadata:
  phase: verify
  version: 1.0.0
  inputs: the claim (best run or a card), ledger.jsonl, cards, eval-protocol.md, code repo
  outputs: experiments/review-NNN.md, a review event in the ledger (pass or fail)
  next: verify-reproducibility, experiment-design
  sources: https://arxiv.org/abs/1807.03341, https://arxiv.org/abs/2207.07048, https://reforms.cs.princeton.edu/
  verified: "2026-12-30"
---

# Research rigor review

The person who ran the experiments is the worst judge of them. A separate, read-only reviewer tries to
break the claim. Where subagents exist, run this as the `research-critic` agent.

## When to use / when not
- Use: whenever `ledger.py status` says `verify`; every 5 loop iterations; before any write-up; when a
  result is much better than expected.
- Not: routine analysis of one experiment (analyze-results).

## Procedure
1. **State the claim** in one sentence with numbers ("R-0031 meets all targets: acc 0.861 ± 0.006").
2. **Reconstruct the path.** List every experiment and run that led to it (`ledger.py leaderboard`,
   cards, `status.md` iteration log). Count how many configurations were tried on dev in total.
3. **Attack it** with the checklist in [references/rigor-checklist.md](references/rigor-checklist.md):
   leakage, test-set use, dev overfitting (many tries, small dev set), selection (best seed or
   checkpoint), baseline fairness (equal tuning and budget), metric gaming (guardrails and
   diagnostics), code bugs (eval mismatch between arms), spec drift (`ledger.py check-spec`).
4. **Verify, do not opine.** Re-run the cheapest checks yourself: recompute the metric from saved
   predictions, diff the arms' configs, re-run the eval of the best checkpoint, grep for test-split
   access in the code. Read 20 raw outputs of the best run.
5. **Write `experiments/review-NNN.md`:** claim, findings ranked Blocker / Major / Minor, each with
   evidence and a concrete fix or follow-up experiment, and a verdict.
6. **Record the verdict** in the ledger (this is what `status` and the loop check):
   `python3 ../experiment-run/scripts/ledger.py event review --run R-NNNN --verdict pass|fail --reason "review-NNN: …"`.
   `pass` only with no open Blocker or Major finding. On `fail`, add the fixes as top hypotheses.

## Rules
- Read-only: do not edit code, cards, the spec or the ledger, except the review file and the event.
- Every finding has evidence (file, run id, number) and a failure scenario. Unverified worries are
  phrased as questions.
- A pass is a claim too: list what was checked, so the next reviewer knows what was not.

## Definition of done
- [ ] Claim stated with numbers; path and number of dev tries reconstructed
- [ ] Every checklist section considered; at least the cheap checks re-run
- [ ] `review-NNN.md` written with ranked findings and a verdict
- [ ] Review event recorded in the ledger
