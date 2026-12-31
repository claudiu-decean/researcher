# Evaluation pitfalls and checks

## Contents
- Leakage taxonomy (Kapoor & Narayanan)
- Checks to run
- LLM judges
- Variance sources
- Agent evals

## Leakage taxonomy (Kapoor & Narayanan, 2023)
| Type | Example | Check |
|---|---|---|
| No clean train/test split | preprocessing or feature selection fitted on all data | fit every transform on train only |
| Duplicates across splits | same document in train and test | exact hash + near-dup (MinHash or embedding cosine > 0.95) |
| Temporal leakage | future data predicts the past | split by time; check max(train date) < min(test date) |
| Illegitimate features | feature encodes the label or is unavailable at prediction time | ablate the most predictive features; ask "known at prediction time?" |
| Non-independence | same patient/user/repo in both splits | group split; count group overlap |
| Sampling bias | test set differs from deployment | compare distributions; add a deployment-like slice |
| Contamination | benchmark in the pretraining data | n-gram overlap tests, canary strings, perturbed or newer items |

## Checks to run (record each in eval-protocol.md)
- Overlap counts between train and dev/test (exact and near-duplicate), and group overlap when grouped.
- A trivial predictor (majority class, mean, random, retrieval-only) scores as expected.
- Label sanity: 50 random dev items reviewed by hand; label error rate estimated.
- Metric implementation tested on a hand-computed toy example.
- The eval runs deterministically for a fixed seed (same score twice).

## LLM judges
- Fix judge model, version, prompt and decoding (temperature 0). Hash the prompt; record it.
- Validate against ≥ 50 human labels; report agreement and a confusion matrix.
- Known biases: position (swap order in pairwise judging), verbosity (prefers longer answers),
  self-preference (judge favours its own family). Mitigate: randomise order, length-controlled rubrics,
  a judge from a different model family.
- Prefer specific binary rubric items ("cites the correct policy section") over 1–10 scales.

## Variance sources (Bouthillier et al., 2021)
Data sampling, weight initialisation, data order, augmentation, dropout, hyperparameter search noise,
non-deterministic GPU kernels, and API model sampling. Randomise the ones you can across seeds, and
estimate the rest with the noise-floor runs. Report variance; never one seed.

## Agent evals
- Grade the end state (tests pass, file exists, database row) rather than the transcript.
- Isolate each trial (fresh environment) so trials cannot leak into each other.
- Run several trials per task: report the success rate and pass^k when reliability matters.
- Read transcripts of a sample of failures; many "agent failures" are grader bugs.
