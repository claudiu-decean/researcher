---
name: research-workflow
description: >-
  Runs an AI research study end to end: frame, survey, experiment loop, verify, report, with gates and
  state in work/reports. Use for /research, a research goal, or iterating to a target.
license: MIT
metadata:
  phase: research
  version: 1.0.0
  inputs: research goal, or an existing study (purpose/study)
  outputs: ~/work/reports/<purpose>/<date>-<study>/ (status.md and the study files)
  next: frame-requirements, survey-literature, experiment-design, verify-research-rigor, report-research
  sources: https://www.anthropic.com/engineering/building-effective-agents, https://ghuntley.com/ralph/, https://github.com/karpathy/autoresearch, https://arxiv.org/abs/2504.08066
  verified: "2026-12-30"
---

# Research workflow

Turns a goal into a verified result through fixed phases. Each phase has one owning skill and an exit
gate. Never skip a gate silently: say which and why in `status.md`.

## When to use / when not
- Use: any goal of the form "get X to Y under Z", "find out whether …", or resuming a study.
- Not: a single analysis or a single run (go straight to that skill).

## Step 0: Orient (always)
1. Resume or create. `python3 scripts/study.py list` shows purposes and studies.
   - Resume: read `status.md` only, then `python3 ../experiment-run/scripts/ledger.py status --study P/S`.
   - New: pick an existing purpose if the goal serves it, else a new one. Then
     `python3 scripts/study.py init --purpose "…" --study "…" --goal "<verbatim>" --project <code repo>`.
     For an existing purpose, read its `learnings.md` and the best runs of earlier studies first.
2. Code and runs stay in the project repo; documents go to the study folder. Set `RESEARCH_STUDY` to the
   study folder for the session so the scripts find it.

## Phases and gates
| # | Phase | Skill | Exit gate |
|---|---|---|---|
| 1 | Requirements | frame-requirements | `requirements.md` complete; **human approves** |
| 2 | Metrics | frame-metrics | `metrics.json` valid (`ledger.py check-spec`), global score defined; **human approves** |
| 3 | Eval protocol | frame-eval-protocol | splits + locked test, leakage checks, baseline and noise-floor runs logged; real baseline numbers in `metrics.json`; then `study.py freeze` |
| 4 | Survey (broad) | survey-literature | evidence table, SOTA, ≥ 5 ranked hypotheses in `hypotheses.md` |
| 5 | Iterate | experiment-design → experiment-run → analyze-results → analyze-learnings | one hypothesis per turn; card has a verdict; learnings and backlog updated |
| 6 | Verify | verify-research-rigor, then verify-reproducibility | review event `pass` on the best run; locked-test run meets targets |
| 7 | Report | report-research | `report.md`; `study.py index` |

Phase 1–2 approvals may be given together. Record every gate in the status gate log with evidence.

## The loop (phase 5)
After each iteration run `ledger.py status` and follow its `state`:
- `continue` → next hypothesis. `plateau` → targeted survey (survey-literature) or pivot; if a targeted
  survey already happened since the plateau began, escalate.
- `verify` → phase 6. `done` → phase 7. `budget` → phase 7 with "not met". `escalated` → stop and ask.
Escalate with `ledger.py event escalate --reason "…"` (resume later with `event resume`).
Every 5 iterations, run verify-research-rigor on the current best run even if not done.

## Autonomous mode (Ralph loop)
For unattended iteration after phase 4, read [references/autonomous-loop.md](references/autonomous-loop.md).
In short: `bash scripts/research_loop.sh --study P/S --max-iterations 10`. Each turn is a fresh agent
fed `LOOP_PROMPT.md`; the frozen inputs never change; stop is machine-checked by the ledger.

## State (one folder per study)
```
<root>/<purpose>/README.md · learnings.md            # purpose index (generated table) and playbook
<root>/<purpose>/<date>-<study>/
  status.md  requirements.md  metrics.json  metrics.md  eval-protocol.md  .frozen.json
  literature/survey-N.md  literature/refs.json  assumptions.md  hypotheses.md
  experiments/E-NNN.md  ledger.jsonl  leaderboard.md  learnings.md  report.md  project.json  LOOP_PROMPT.md
```
Root: `$RESEARCH_REPORTS_DIR`, default `~/work/reports`. `status.md` stays one screen: update phase,
iteration, best run, next action, and one iteration-log row per turn.

## Operating rules
- **Goalposts are frozen.** Changing requirements, metrics or the protocol after the freeze needs human
  re-approval (`study.py freeze --reapprove "…"`) and `ledger.py rescore`. Never edit them to pass.
- **One change per experiment, prediction first.** No run without a card (experiment-design).
- **Everything is logged.** Every run, including failed and killed ones, goes in the ledger.
- **The test set is locked.** Only verify-reproducibility touches it, once per candidate.
- **Delegate noisy work.** Where subagents exist: `literature-scout` for surveys, `results-analyst`
  for analysis, `research-critic` for rigor review. Ask each for a summary of at most 30 lines.
- **Be honest.** Report negative results, failed runs and unmet targets plainly.

## Definition of done
- [ ] Every gate passed or skipped with a reason in the gate log
- [ ] `ledger.py status` says `done`, `budget`, or `escalated`, and status.md says the same
- [ ] `leaderboard.md`, `learnings.md` (study and purpose) and `report.md` are current
- [ ] `study.py index` ran, so the purpose README and INDEX.md list the study
