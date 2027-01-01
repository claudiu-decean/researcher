---
name: experiment-design
description: >-
  Turns assumptions into ranked hypotheses and a preregistered experiment card
  with a decision rule. Use to design an experiment or ablation.
license: MIT
metadata:
  phase: experiment
  version: 1.0.0
  inputs: assumptions.md, hypotheses.md, learnings.md, survey files, ledger.py status
  outputs: experiments/E-NNN.md (card), updated hypotheses.md and assumptions.md
  next: experiment-run
  sources: https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook, https://www.cos.io/initiatives/prereg
  verified: "2026-12-30"
---

# Experiment design

An experiment is a question to reality with a prediction written down first. The card is a
preregistration: everything above `## Results` is frozen once the first run of any kind starts. Only
its Training checks line may be corrected until the first full run.

## When to use / when not
- Use: before every run that is not a baseline or a rerun; when the backlog needs ranking.
- Not: executing the runs (experiment-run) or judging results (analyze-results).

## Procedure
1. **Assumptions.** Make sure the beliefs behind the plan are in `assumptions.md`, each with a belief
   level (0–1) and what would falsify it. The best experiments test the assumption that is most
   uncertain and matters most.
2. **Hypotheses.** Each row in `hypotheses.md`: "If we X, metric Y moves by about Z, because W."
   Must be falsifiable and name the assumption it tests.
3. **Rank** by priority = expected gain (global-score points) × probability ÷ cost. Prefer cheap,
   informative experiments early (small scale, short runs) and expensive ones once the cheap signal is
   positive. Write the ranking; the top open row is the next experiment.
4. **Write the card** `experiments/E-NNN.md` from [templates/experiment-card.md](templates/experiment-card.md)
   (next free number). Fill every section:
   - **Design**, following the Deep Learning Tuning Playbook: one **scientific** variable (what you
     test); **nuisance** variables tuned separately per arm so the comparison is fair (e.g. learning
     rate when comparing architectures); everything else **fixed**, including the data version and the
     eval harness commit. If tuning a nuisance variable is too costly, fix it and write the caveat.
   - **Baseline/control:** the run id it is compared with (usually the current best).
   - **Seeds:** at least the number set in eval-protocol.md; **budget** and an **abort rule**.
   - **Prediction:** expected effect with a range, from the survey or a learning.
   - **Decision rule:** what result means confirmed, refuted, inconclusive, using the MDE from the
     noise floor. Decide what you will do in each case before you see the result.
   - **Smoke test:** the smallest run that proves the pipeline works.
5. **Check** the card: `python3 ../experiment-run/scripts/ledger.py check-card E-NNN.md`, then set
   the hypothesis to `running (E-NNN)`.

## Rules
- One scientific variable per experiment. Multi-factor sweeps are allowed only when the card names
  them as a factorial design and analyze-results will test the factors.
- Ablations are experiments: remove one component of the best run and predict the drop.
- Do not re-run a refuted hypothesis with small changes without a new reason (a learning or a paper).
- An experiment that cannot change what you do next is not worth running.

## Definition of done
- [ ] Card exists with all sections filled; `check-card` passes
- [ ] Prediction and decision rule written before any run
- [ ] `hypotheses.md` re-ranked; the chosen row marked running
