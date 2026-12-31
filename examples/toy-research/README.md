# Toy research project

A tiny, fast, stdlib-only "training" script for trying the pack end to end without a GPU.
`train.py` trains logistic regression on a synthetic task whose label depends on a feature
interaction (`x1·x2`), so there is something real to discover: the linear baseline scores about
0.78 dev accuracy (seed noise ±0.03, so the noise floor matters), feature crosses reach about 0.87,
and polynomial features score as well but break a 5 ms latency guardrail.

Suggested goal: **"reach dev accuracy ≥ 0.85 while keeping latency below 5 ms per item"**.

```bash
cp -R examples/toy-research /tmp/toy && cd /tmp/toy && git init -q && git add -A && git commit -qm init
scripts/install.sh --project /tmp/toy             # from the pack repo
RESEARCH_REPORTS_DIR=/tmp/reports claude          # then: /research <goal>
python3 train.py --features linear --seed 0 --out runs/baseline-s0   # what a baseline run looks like
```
