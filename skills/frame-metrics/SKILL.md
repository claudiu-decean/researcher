---
name: frame-metrics
description: >-
  Maps requirements to primary, guardrail and diagnostic metrics plus one global score that ranks
  runs. Use for metrics, success criteria, a north-star metric, or how to score runs.
license: MIT
metadata:
  phase: frame
  version: 1.0.0
  inputs: approved requirements.md
  outputs: metrics.json (machine spec), metrics.md (rationale)
  next: frame-eval-protocol
  sources: https://developers.openai.com/api/docs/guides/evaluation-best-practices, https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents
  verified: "2026-12-30"
---

# Frame metrics

Every requirement becomes a metric, and the primary metrics combine into **one global score** that
puts every run on a single leaderboard and says how far we are from done.

## When to use / when not
- Use: after requirements are approved, or when the current metric no longer reflects the goal.
- Not: statistical testing of results (analyze-results) or building the eval data (frame-eval-protocol).

## The model
- **Primary** metrics are scored. Each has `baseline`, `target`, `direction` and `weight`.
  Progress = (value − baseline) / (target − baseline): 0 at baseline, 1 at target.
- **Guardrails** are pass/fail limits (`threshold`); a breach disqualifies the run (DQ).
- **Diagnostics** explain behaviour (loss, calibration, per-slice scores) and are never scored.
- **Global score** = weighted mean of progress, each clipped to [floor, cap] (defaults −1, 1). With
  cap 1.0, **score 1.0 means every primary target is met**; ties at 1.0 rank by the uncapped score.
`ledger.py` implements this exactly; never compute scores by hand.

## Procedure
1. **One row per requirement.** Must requirements that are qualities → primary; hard limits (latency,
   memory, cost, safety, fairness floor) → guardrails. Add 2–4 diagnostics you will need to debug.
2. **Define each metric precisely** in `metrics.md`: split, exact computation, aggregation, units.
   Prefer metrics that are cheap, low-variance and close to the real use. For metric choices by task
   type, read [references/metric-design.md](references/metric-design.md).
3. **Weights.** Default equal. Change only for a stated reason ("R1 is the business goal: 0.7").
   Keep at most 3–4 primaries; more dilutes the score.
4. **Baseline values.** Use measured numbers. Until frame-eval-protocol has run the baseline, put
   estimates and mark them; replace them with the measured run-0 values before `study.py freeze`.
5. **Goodhart check.** For each primary, write how it could be gamed and which guardrail or diagnostic
   catches that (`metrics.md` table). Add a guardrail if nothing does.
6. **Done, plateau and budget.** Set `done` (default: score ≥ 1.0, rigor review and locked-test
   verification required), `plateau` (window, min gain; the noise floor raises it automatically) and
   `budget` (max runs, GPU-hours, $) from the requirements. `max_runs` counts training runs: a record
   with 5 seeds is 5. Guardrails are inclusive (≤ / ≥); add `"strict": true` for "< 5 ms".
7. **Validate:** `python3 ../experiment-run/scripts/ledger.py check-spec --study <study>`.
8. **Gate: human approval** of the metric tree and global score (≤ 15 lines). Record it in status.md.

## Rules
- The global score exists to rank runs. Report every primary metric with its CI as well; never only
  the score.
- Never change a metric after the freeze to make a run look better. A real change needs re-approval and
  `ledger.py rescore`, and is logged under Decisions in status.md.
- LLM-judged metrics need a judge calibrated against human labels (frame-eval-protocol) before they count.

## Definition of done
- [ ] Every requirement maps to a metric; each primary has numeric baseline, target, weight
- [ ] `ledger.py check-spec` passes
- [ ] `metrics.md` explains computation, weights and gaming risks
- [ ] Human approval recorded; phase set to "Eval protocol"
