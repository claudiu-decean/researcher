---
name: analyze-learnings
description: >-
  Distils results into a learnings playbook, updates beliefs, and picks the next move: refine, pivot,
  targeted survey, verify, stop or escalate. Use after each experiment or when stuck.
license: MIT
metadata:
  phase: analyze
  version: 1.0.0
  inputs: card with Results, ledger.py status, learnings.md, assumptions.md, hypotheses.md
  outputs: learnings.md (study and purpose), updated assumptions.md and hypotheses.md, status.md row
  next: experiment-design, survey-literature, verify-research-rigor, report-research
  sources: https://arxiv.org/abs/2604.08590, https://arxiv.org/abs/2605.20025
  verified: "2026-12-30"
---

# Analyze learnings

Results are about one experiment; learnings are what we now believe and what that implies. The study's
`learnings.md` is the playbook every later iteration (and every later study of the same purpose) starts
from, so keep it short, specific and evidenced.

## When to use / when not
- Use: after analyze-results gives a verdict; when the ledger says `plateau`; at the end of a study.
- Not: computing statistics (analyze-results) or writing the final report (report-research).

## Procedure
1. **Extract 0–3 learnings** from the card. Each row: insight, evidence (run ids, effect ± CI),
   confidence (high / medium / low), implication. A refuted hypothesis is a learning too. Good:
   "Warmup > 2k steps does not help at this scale (Δ −0.002 ± 0.004, R-0012..14); stop tuning it."
   Bad: "Warmup matters."
2. **Update beliefs.** Move the belief of each tested assumption in `assumptions.md` up or down, and
   mark it supported, refuted or open. Add assumptions the results exposed.
3. **Re-rank the backlog.** Adjust expected gain and probability of related hypotheses; drop those the
   learning makes pointless (with the reason); add the follow-ups the learning suggests.
4. **Open questions.** If the result raised a question the literature might answer ("why does X stop
   helping above 1B tokens?"), add it under "Open questions for the literature".
5. **Decide the next move** from `ledger.py status` and the learnings:
   | Situation | Move |
   |---|---|
   | Confirmed, and more of the same is promising | **refine**: next hypothesis in the same direction |
   | Refuted or inconclusive twice in one direction | **pivot**: top hypothesis from another direction |
   | `plateau`, or open questions pile up, or results contradict the survey | **targeted survey** (survey-literature) |
   | `verify` (dev targets met) | **verify** (verify-research-rigor, then verify-reproducibility) |
   | `budget` exhausted, or `done` | **stop**: report-research |
   | plateau after a targeted survey, the target looks infeasible, or a human decision is needed | **escalate**: `ledger.py event escalate --reason "…"` |
6. **Promote** learnings with high confidence that should hold beyond this study (other data, other
   scale) to the purpose's `../learnings.md`, citing the study and runs.
7. **Record** one row in the status.md iteration log (hypothesis, experiment, verdict, best score after,
   next move) and update Phase, Iteration, Best run and Next action.

## Rules
- Every learning cites runs. No evidence, no learning.
- Keep `learnings.md` under ~40 rows: merge duplicates, retire learnings that later runs overturned
  (mark them, do not delete).
- Escalating is a valid outcome, not a failure. Say plainly when the target looks out of reach.

## Definition of done
- [ ] Learnings added with evidence and confidence (or "no new learning" noted)
- [ ] Assumptions and hypothesis ranking updated
- [ ] Next move chosen from the table and written in status.md
- [ ] General learnings promoted to the purpose's learnings.md
