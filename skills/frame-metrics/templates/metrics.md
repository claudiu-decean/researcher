# Metrics: {{study_text}}

The machine-readable spec is `metrics.json`; this page explains it to humans. Both are frozen at the gate.

## Global score (leaderboard)
`global_score = Σ wᵢ · clip((valueᵢ − baselineᵢ) / (targetᵢ − baselineᵢ), floor, cap)` over primary
metrics, with weights normalised to 1. 0 = baseline, 1.0 = every primary target met. A breached
guardrail disqualifies the run (DQ). Ties at 1.0 are broken by the uncapped score.

## Metric tree
| Requirement | Metric | Role | Direction | Baseline | Target / threshold | Weight | Why this metric |
|---|---|---|---|---|---|---|---|
| R1 | <name> | primary | max | <measured> | <from requirements> | <w> | <how it reflects the requirement> |

## Measurement
<For each metric: dataset/split, exact computation, aggregation, units, how often it is measured.>

## Gaming risks (Goodhart check)
| Metric | How it could be gamed | Guard |
|---|---|---|

## Approval
- Approved by <name> on <date> · spec hash: <from study.py freeze>
