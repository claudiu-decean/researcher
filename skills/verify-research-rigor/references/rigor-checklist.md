# Rigor checklist

## Contents
- Data and leakage
- Evaluation integrity
- Selection and overfitting
- Baselines and fairness
- Statistics
- Metric gaming
- Implementation
- Reporting

## Data and leakage
- [ ] Leakage checks in eval-protocol.md were run and still hold for the data version the best run used
- [ ] No preprocessing, normalisation or feature selection fitted on dev/test
- [ ] Group/time split respected; no shared users, documents or near-duplicates across splits
- [ ] Pretrained components were not trained on the eval data (contamination check)

## Evaluation integrity
- [ ] Same harness commit, split, item set and decoding settings for all compared runs
- [ ] The test split was not read by any experiment (grep the code and logs; check ledger `split`)
- [ ] LLM judges: same judge and prompt for all arms; agreement with humans recorded
- [ ] Metric recomputed from saved predictions matches the logged value

## Selection and overfitting
- [ ] Number of dev configurations tried is known; with many tries and a small dev set, the best score
      is optimistic (winner's curse). A fresh dev resample or the locked test run is required
- [ ] No best-seed or best-checkpoint picking reported as the mean result
- [ ] Early stopping, checkpoint selection and threshold tuning used dev only, and the same rule for all arms

## Baselines and fairness
- [ ] The strongest known baseline from the survey is included or its absence justified
- [ ] Baseline got the same tuning budget (nuisance variables tuned) and compute
- [ ] Improvement holds against the current best, not just the original baseline

## Statistics
- [ ] ≥ 3 seeds (or the protocol's number); CIs reported; paired tests used where possible
- [ ] Effects exceed the noise floor / MDE; clustered SEs where items are grouped
- [ ] Multiple comparisons acknowledged

## Metric gaming
- [ ] Guardrails hold with their CIs, not just means
- [ ] Diagnostics (length, cost, per-slice) show no sacrifice hidden by the average
- [ ] 20 raw outputs read: the improvement is real behaviour, not a formatting or judge artefact

## Implementation
- [ ] Config diff between arms shows only the scientific variable (plus tuned nuisance values)
- [ ] `git_dirty` false for the reported runs, or the diff is recorded
- [ ] No silent failures (empty outputs counted as correct, crashed items dropped from the denominator)

## Reporting
- [ ] Negative and failed results are in the ledger and mentioned
- [ ] Claims match the evidence's scope (data, scale, setting); limitations listed
