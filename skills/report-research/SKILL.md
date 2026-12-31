---
name: report-research
description: >-
  Writes the final study report: results vs requirements, leaderboard, learnings, negative results,
  limitations and a REFORMS reproducibility appendix. Use to write up or close a study.
license: MIT
metadata:
  phase: report
  version: 1.0.0
  inputs: the whole study folder
  outputs: report.md; purpose README and INDEX.md regenerated
  sources: https://reforms.cs.princeton.edu/, https://neurips.cc/public/guides/PaperChecklist, https://arxiv.org/abs/1810.03993, https://arxiv.org/abs/1803.09010
  verified: "2026-12-30"
---

# Research report

The report is what people read instead of the study folder. It must be honest about what was and was
not shown, and every number in it must trace to a ledger record.

## When to use / when not
- Use: `ledger.py status` is `done`, `budget` or `escalated`, or the user wants a write-up now (then
  label it an interim report).
- Not: per-experiment notes (those live on the cards).

## Procedure
1. **Gather** with scripts, not memory: `ledger.py status`, `ledger.py leaderboard --write`,
   `learnings.md`, the cards of the best run and the key ablations, reviews, survey answers.
2. **Write `report.md`** from [templates/report.md](templates/report.md):
   - Summary of five sentences, with the headline number on the **locked test set** with its CI.
   - Requirements vs results: one row per requirement, met or not.
   - Leaderboard top rows, what we learned (strongest first, refuted hypotheses included), method.
   - Limitations and threats to validity, including every open rigor finding and any test retest.
   - Recommendation and next steps (what a follow-up study under this purpose should try first).
3. **Reproducibility appendix:** fill the REFORMS-based table: where each item is documented, plus the
   one command that reproduces the best run. Add the NeurIPS-checklist items that apply.
4. **Artefacts.** If the study produced a model to hand over, add a short model card (intended use,
   data, metrics by slice, limitations). If it produced a dataset, add a datasheet stub (motivation,
   composition, collection, licence). Put them next to report.md.
5. **Close the study.** Set status.md Phase to "Done" or "Stopped (reason)"; promote final learnings
   to the purpose's `learnings.md`; run `python3 ../research-workflow/scripts/study.py index`.

## Rules
- Every number cites a run id. Dev and test numbers are labelled as such.
- Negative results and unmet requirements are reported as plainly as successes.
- Do not round away uncertainty: give the CI or SE next to each headline number.

## Definition of done
- [ ] `report.md` complete; every number traceable to the ledger
- [ ] Reproducibility appendix filled with a working reproduction command
- [ ] Model card / datasheet stub added when applicable
- [ ] status.md closed, learnings promoted, `study.py index` run
