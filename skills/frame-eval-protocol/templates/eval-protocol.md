# Evaluation protocol: {{study_text}}

## Data and splits
| Split | Source | Size | Purpose | Who may look |
|---|---|---|---|---|
| train | <source, version/hash> | <n> | fitting | experiments |
| dev | <source, version/hash> | <n> | every comparison, leaderboard | experiments |
| test (locked) | <source, version/hash> | <n> | once, in verify-reproducibility | verify only |

- **Split rule:** <random / by time / by user / by document; why it matches deployment>
- **Leakage checks run:** <dedup train-vs-dev/test (exact and near-duplicate), temporal, entity overlap, benchmark contamination> → <result>

## Baselines
| ID | Baseline | Why it is a fair comparison | Run id |
|---|---|---|---|
| B0 | <simplest sensible baseline> | | R-0001 |
| B1 | <strongest known baseline from the survey> | | |

## Noise floor
- Baseline rerun with <k> seeds: global score sd = <x>, primary metric sd = <y> (runs tagged `noise-floor`)
- Minimum detectable effect at n=<n>, power 0.8: <from stats.py mde>
- **Seeds per experiment:** <k> · **Comparison:** paired per-item (stats.py paired), clustered by <unit> if items are grouped

## Judges and graders (if any)
- <LLM judge / rubric / human>: agreement with <n> human labels = <κ or accuracy>; prompt version <hash>

## Decision rules
- A change "helps" if the paired 95% CI of the primary-metric difference excludes 0 and the gain exceeds the noise floor.
- The test split is used once per candidate, recorded in the ledger (`--split test --verifies R-…`).
