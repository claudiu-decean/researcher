# Report: <study title>

- **Purpose:** <purpose> · **Study:** `<purpose>/<study>` · **Dates:** <start – end> · **Outcome:** <met | not met | stopped (reason)>

## Summary
<Five sentences: question, what worked, the headline number with CI on the locked test set, what did not, the recommendation.>

## Requirements vs results
| Req | Metric | Target | Baseline | Best dev (mean ± CI) | Locked test | Met? |
|---|---|---|---|---|---|---|

## Leaderboard (top runs)
<Paste the top of leaderboard.md.>

## What we learned
<Learnings with evidence, strongest first. Include refuted hypotheses and negative results.>

## Method
<Final approach and how it differs from the baseline; key ablations.>

## Limitations and threats to validity
<Data, eval, generalisation, compute, anything the rigor review flagged.>

## Recommendation and next steps

## Reproducibility appendix (REFORMS-based)
| Item | Where |
|---|---|
| Study goal and population / data scope | requirements.md |
| Data provenance, versions, licences | eval-protocol.md |
| Splits and leakage checks | eval-protocol.md |
| Preprocessing and features | experiment cards |
| Models, hyperparameters, search ranges | ledger.jsonl params |
| Metrics, uncertainty, statistical tests | metrics.md, stats outputs on cards |
| Seeds, compute, cost | ledger.jsonl |
| Code and commit for every reported number | project.json, ledger.jsonl git_commit |
| Reproduction command for the best run | <command> |
| Limitations and generalisability | above |
