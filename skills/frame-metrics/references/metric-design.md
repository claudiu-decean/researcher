# Metric design patterns

## Contents
- Choosing metrics by task type
- Turning requirements into metrics
- Weighting and the global score
- Goodhart and gaming
- Worked example

## Choosing metrics by task type
| Task | Primary candidates | Guardrails | Diagnostics |
|---|---|---|---|
| Classification | macro-F1 (imbalance), accuracy, AUROC, recall at fixed precision | per-group recall floor, calibration (ECE) cap | confusion matrix, per-class F1 |
| Regression / forecasting | MAE, RMSE, MAPE (no zeros), pinball loss (quantiles) | worst-segment error cap | residual plots by segment |
| Retrieval / RAG | recall@k, nDCG@k, MRR; answer correctness | latency p95, cost per query, citation accuracy | retrieval vs generation error split |
| LLM generation | task success / exact match, rubric score from a calibrated judge, pass@k (code) | refusal/harm rate, format validity, length, cost | judge disagreement, per-category scores |
| Agents | task completion rate (end state checked, not transcript), pass^k consistency | cost, steps, unsafe actions, timeouts | failure taxonomy counts |
| Training efficiency | val loss / bpb at a fixed budget, tokens-to-target | memory, wall time, stability (no NaN) | grad norm, loss curve shape |
| RL | mean return over ≥ 5 seeds with IQM, success rate | constraint violations | variance across seeds, entropy |
| Efficiency / serving | latency p50/p95, throughput, $/1k requests | quality floor (primary turned guardrail) | GPU utilisation |

Notes:
- Prefer **paired, per-item** metrics so that analyze-results can use paired tests.
- For agents, grade the **outcome** (final state), not the path; run several trials per task and report
  consistency (pass^k) when users need reliability.
- Use pass@k only when users really get k tries.

## Turning requirements into metrics
1. Requirement says "good": find the user-visible failure and count it ("answers wrong on billing
   questions" → error rate on the billing slice).
2. Requirement is a constraint: guardrail with a threshold from the requirement, measured the same way
   it will be in deployment (hardware, batch size, input lengths).
3. Requirement is long-horizon (retention, revenue): use a proxy you can measure offline, and write
   down why it should correlate, as an assumption in `assumptions.md`.

## Weighting and the global score
- Equal weights unless the requirements rank the needs. Write the reason in metrics.md.
- Cap 1.0 means over-achieving one metric cannot hide a missed target. Raise the cap only if the
  requirements value surplus ("faster is always better") and say so; `targets_met` still needs each
  primary ≥ 1.
- A floor of −1 keeps one catastrophic metric from dominating the ranking; a guardrail is the better
  tool for anything that must never get worse.
- If baseline equals target for a metric, it is not a primary: make it a guardrail ("must not regress").

## Goodhart and gaming
| Pattern | Example | Guard |
|---|---|---|
| Length/verbosity gaming | judge prefers long answers | length diagnostic, judge rubric with length penalty |
| Format overfitting | exact match up via formatting tricks | normalised matching, human spot check |
| Slice sacrifice | average up, minority slice down | per-slice guardrail |
| Eval contamination | test items seen in training | leakage checks in eval protocol |
| Cost blow-up | quality up with 10× tokens | cost guardrail |

## Worked example
Requirement R1 "support answers correct ≥ 85%" (baseline 72%), R2 "p95 latency ≤ 800 ms", R3 "cost
≤ $2 per 1k queries". Primary: accuracy (baseline 0.72, target 0.85, weight 1). Guardrails: latency
p95 ≤ 800, cost ≤ 2.0. A run at accuracy 0.80 scores (0.80 − 0.72)/(0.85 − 0.72) = 0.615; at 0.86 it
scores 1.0 (capped) with targets_met true, unless latency is 900 ms, which makes it DQ.
