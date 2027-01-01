# E-NNN: <short title>

- **Hypothesis:** H-NNN · **Tests assumption:** A-N · **Parent experiment:** <E-NNN or none>
- **Date:** <YYYY-MM-DD> · **Metric spec hash:** <ledger.py check-spec> · **Status:** planned

## Motivation
<Which learning, paper or assumption led here, with ids (L-NN, P-NNN, A-N).>

## Hypothesis
<If we change X, then Y improves by about Z, because W.>

## Prediction
<Expected effect on the primary metric(s) and global score, with a range; what each guardrail does.>

## Design
- **Scientific variable (the one thing that changes):** <X: values>
- **Nuisance variables (tuned per arm, budget):** <e.g. learning rate, 4 values each>
- **Fixed variables:** <everything else, incl. data version and eval code commit>
- **Baseline / control:** <run id>
- **Seeds:** <k> · **Budget:** <GPU-hours / wall clock> · **Abort rule:** <e.g. loss NaN or dev score < baseline − 0.1 after 20% of steps>
- **Smoke test:** <tiny run that proves the pipeline works end to end>
- **Training checks:** <samples to overfit and the floor of each loss term, or n/a if nothing is trained>

## Decision rule
- **Confirmed if:** <e.g. paired 95% CI of Δaccuracy above 0 and Δscore ≥ MDE, no guardrail breach>
- **Refuted if:** <e.g. CI upper bound below the MDE>
- **Inconclusive:** <otherwise; next step: more seeds / bigger effect / drop>

<!-- Everything above is frozen once the first run of any kind starts. Only the Training checks line may be corrected until the first full run. Append below only. -->

## Results
- **Runs:** <R-NNNN, …> · **Verdict:** <confirmed | refuted | inconclusive>
- **Training checks outcome:** <each check: pass or what was fixed, or n/a>
- **Observed vs predicted:** <numbers with CI (stats.py)>
- **Surprises:** <anything unexpected, incl. slices>
- **Deviations from plan:** <none | what changed and why>
- **Learnings added:** <L-NN>
