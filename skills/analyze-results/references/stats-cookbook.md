# Statistics cookbook

## Contents
- Which test when
- Reading the outputs
- Power and sample size
- Common mistakes

## Which test when
| Situation | Command | Why |
|---|---|---|
| Two systems, same eval items | `stats.py paired A B` | per-item pairing removes item difficulty variance; far more power than comparing means |
| Items come in groups (passages, users, repos, conversations) | `stats.py paired A B --clusters C` | clustered SE (Miller 2024); naive SE can be 3× too small |
| One system's score with error bars | `stats.py ci FILE [--clusters C] [--bootstrap 2000]` | SE of the mean; bootstrap for skewed metrics |
| Seed-level results only (no per-item scores) | `stats.py seeds "a…" "b…"` | Welch t-test across seeds |
| How many items/seeds to detect an effect | `stats.py mde --values "noise-floor scores" --n N [--paired]` | power analysis before running |
| Many arms / slices | run pairwise tests, then correct (Holm) or report as exploratory | multiple comparisons inflate false positives |
| RL or highly skewed returns | `stats.py ci` with `--bootstrap`; report IQM and per-seed values | Henderson et al. 2018; Agarwal et al. 2021 |

## Reading the outputs
- `diff` is B − A; `ci95` excludes 0 → difference distinguishable from noise at 5%.
- `p_perm` is a sign-flip permutation p-value on paired differences (clusters flipped as units).
- `corr` close to 1 means pairing helps a lot (most variance is item difficulty).
- Practical significance: compare `diff` with the MDE and the target gap, not just with 0.

## Power and sample size
MDE ≈ (z₁₋α/₂ + z_power) · sd · √(2/n) for independent groups, or · sd_diff · √(1/n) for paired.
If the MDE is larger than the gain you need, add eval items (cheapest), seeds, or test a bigger change.

## Common mistakes
- Comparing two means with overlapping error bars by eye (use the paired test).
- One seed per arm. Report ≥ 3; 5+ when the noise floor is large.
- Selecting the best seed or best checkpoint on the dev set and reporting it as the dev result.
- Tuning the baseline less than the method (unfair comparison; nuisance variables).
- Reporting relative improvement on a tiny base ("+50%" from 2% to 3%) without absolute numbers.
- Treating the LLM judge's score as ground truth without its agreement rate.
