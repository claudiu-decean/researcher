# Requirements: {{study_text}}

- **Purpose:** {{purpose_text}} · **Study:** `{{study_ref}}` · **Date:** {{date}}
- **Goal (verbatim):** {{goal}}
- **Owner / approver:** <name>

## Problem
<One paragraph: who needs what, why now, what it costs today, what changes if we succeed.>

## Requirements
Each requirement is measurable and becomes at least one metric in metrics.json.

| ID | Requirement | Kind | Target | Must / Should |
|---|---|---|---|---|
| R1 | <capability or quality, e.g. "answer accuracy on support questions"> | quality | <e.g. ≥ 0.85 exact match> | Must |
| R2 | <constraint, e.g. "p95 latency on an A10"> | constraint | <e.g. ≤ 300 ms> | Must |

## Constraints
- **Compute / budget:** <GPU type, GPU-hours, $, wall-clock deadline>
- **Data:** <available data, licences, privacy, what may not be used>
- **Models / tools allowed:** <open weights only? API models? licences>
- **Deployment:** <hardware, memory, latency, cost per call>

## Non-goals
- <explicitly out of scope>

## Done means
<The observable condition that ends the study, in one sentence: e.g. "global score ≥ 1.0 on dev, confirmed
on the locked test set, with no guardrail breach".>

## Assumptions and risks
- <assumption the framing rests on; how we would know it is wrong>

## Open questions
| Question | Owner | Default if unanswered |
|---|---|---|
