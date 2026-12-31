# Search recipes

## Sources
| Source | Good for | How |
|---|---|---|
| arXiv API | newest preprints, full-text links | `lit_search.py search --source arxiv` |
| Semantic Scholar Graph API | citations, venues, snowballing | `lit_search.py search --source s2`, `snowball` |
| OpenReview | reviews and rebuttals (quality signal), ICLR/NeurIPS submissions | web search `site:openreview.net` |
| Hugging Face papers / model cards | popular recent methods, released checkpoints | web search |
| GitHub | reference implementations, reproduction issues | web search `"paper title" github`; read issues for failed replications |
| Leaderboards and benchmark sites | SOTA numbers and their eval settings | check that the settings match ours |
| Lab blogs / technical reports | engineering details missing from papers | treat as lower-evidence unless numbers are given |

Without network access, say so and limit the survey to what is in the repo and known references,
marking every claim as unverified.

## Query patterns
- Task + method family: `"long-context retrieval" sparse attention`
- Benchmark name + "state of the art" / year filter: `GSM8K --year 2025-`
- Problem symptom: `"loss spikes" "large batch" training instability`
- Negative results: `"does not improve" OR "fails to" <method>`
- Surveys first: `survey <topic>` then snowball their references.

## Screening rules (write before screening)
- Setting: same task family and comparable scale (within ~10× in data/model size).
- Evidence: reports numbers on a named benchmark or dataset; ablation of the claimed component.
- Recency: default last 3 years, plus foundational papers found by snowballing.

## Quality appraisal (one line per paper)
Seeds reported? Error bars? Strong baselines tuned equally? Ablations? Code? Independent replications
(forward citations that confirm or fail)? Venue and review signal? Mark quality high / medium / low.

## Targeted surveys
Start from the question and the exact symptom from the ledger ("gain disappears above lr 3e-4"),
search the symptom, and snowball forward citations of the paper whose idea you tested — later work
often reports when and why it stops working.
