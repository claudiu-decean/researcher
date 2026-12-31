# The research lifecycle

## Study flow

```mermaid
flowchart TD
  I[research-workflow<br/>study.py init: purpose / date-study] --> R[frame-requirements]
  R -->|human approves| M[frame-metrics<br/>primary · guardrail · diagnostic<br/>global score]
  M -->|human approves| E[frame-eval-protocol<br/>splits · locked test · leakage<br/>baseline + noise floor]
  E --> F[study.py freeze<br/>pinned inputs]
  F --> S[survey-literature<br/>broad]
  S --> D[experiment-design<br/>hypothesis → preregistered card]
  D --> X[experiment-run<br/>smoke test · seeds · ledger.py log]
  X --> A[analyze-results<br/>paired tests · CIs · verdict]
  A --> L[analyze-learnings<br/>learnings · beliefs · next move]
  L -->|refine / pivot| D
  L -->|plateau / open questions| T[survey-literature<br/>targeted]
  T --> D
  L -->|dev targets met| V[verify-research-rigor<br/>separate critic]
  V -->|fail: fixes become hypotheses| D
  V -->|pass| P[verify-reproducibility<br/>clean rerun · locked test once]
  P -->|test short of target| L
  P -->|done| W[report-research<br/>REFORMS appendix]
  L -->|budget / escalate| W
```

## Gates

| Gate | Owner | Evidence |
|---|---|---|
| Requirements approved | human | gate row in status.md |
| Metrics and global score approved | human | gate row; `ledger.py check-spec` |
| Inputs frozen | study.py freeze | `.frozen.json` hashes; `ledger.py` refuses to log if they change |
| Experiment preregistered | experiment-design | `ledger.py check-card` before the first run |
| Verdict | analyze-results | Results section, verdict word, stats on the card |
| Rigor review | research-critic | `ledger.py event review --verdict pass` on the best run |
| Locked test | verify-reproducibility | one `--split test --verifies` record (a retest needs a recorded reason) |
| Done | ledger | `ledger.py status --exit-code` = 0 |

`ledger.py status` states: `continue` (10), `plateau` (11), `budget` (12), `escalated` (13),
`verify` (14), `done` (0). The interactive workflow and the autonomous loop both follow these.

## Autonomous mode
`research_loop.sh` runs the loop part (design → run → analyze → learn) one hypothesis per fresh agent
iteration, in the style of Huntley's Ralph loop and Karpathy's autoresearch. Details:
[skills/research-workflow/references/autonomous-loop.md](../skills/research-workflow/references/autonomous-loop.md).

## Documentation layers (standard for every experiment)
1. **Card before the run** (preregistration): hypothesis, prediction, design, decision rule.
2. **Run record during the run**: one ledger line, MLflow/W&B-compatible fields, failures included.
3. **Results after the run**, appended to the card: verdict, stats, surprises, deviations.
4. **Report at the end**: results vs requirements, learnings, REFORMS-based reproducibility appendix.

## Agents per phase
`research-lead` (orchestration) · `requirements-analyst` (frame) · `literature-scout` (survey, read-only
with web) · `experimenter` (design and run) · `results-analyst` (analysis, read-only) · `research-critic`
(rigor review, read-only) · `research-writer` (report).
