---
description: "Run an AI research study end to end: requirements, metrics, eval protocol, survey, experiment loop, verification, report"
argument-hint: "<research goal> or <purpose/study> to resume"
---

Use the research-workflow skill for: $ARGUMENTS

1. Resume the study if one is named (status.md + `ledger.py status`); otherwise create it with
   `study.py init` under the right purpose.
2. frame-requirements, then frame-metrics: STOP for my approval of both.
3. frame-eval-protocol: baseline and noise floor, then `study.py freeze`.
4. survey-literature (broad), then iterate: experiment-design → experiment-run → analyze-results →
   analyze-learnings, one hypothesis per iteration, until `ledger.py status` says verify, plateau,
   budget or escalated.
5. verify-research-rigor and verify-reproducibility, then report-research.
Tell me the study path at the start and stop whenever a gate or an escalation needs me.
