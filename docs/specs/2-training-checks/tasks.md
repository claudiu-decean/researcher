# Tasks 2: training checks before a full run

Spec: ./spec.md · Design: ./design.md (the test cases are in its test approach)
Verify (each pack): `python3 scripts/validate.py && python3 scripts/sync.py --check && python3 -m unittest discover -s tests`

## PR 1: researcher

### T1: The checks and the link to them (AC1–AC4)
- Tests: TC1, TC2
- [x] Failing tests in `tests/test_pack.py`
- [x] Write `skills/experiment-run/references/training-checks.md`; link it from step 2 and the definition of done in `SKILL.md`; update `sources`, `verified` and `version`
- [x] Add the sources to `docs/sources.md`
- Depends on: none

### T2: Record the outcome on the card (AC5)
- Tests: TC3
- [x] Failing tests: the template has both lines; `check-card` accepts a new and an old card
- [x] Edit `skills/experiment-design/templates/experiment-card.md`
- Depends on: T1

### T3: Verify PR 1 (AC1, AC4, AC7)
- Tests: TC4, TC6, TC7
- [x] Add the checks to `expected_behavior` in `evals/experiment-run.json`
- [x] Run `sync.py`, the full suite, the two dry runs and the trigger evals; write the evidence in `spec.md`
- Depends on: T1, T2

## PR 2: software_factory

### T4 [P]: Tested PyTorch patterns (AC6)
- Tests: TC5
- [x] Run the new patterns on real torch in a scratch folder, and plant one bug for each: a wrong final layer, a transposed batch, a detached loss term
- [x] Edit `references/testing-patterns.md` and the Testing section of `SKILL.md` in `skills/stack-python-pytorch/`
- Depends on: none

### T5: Verify PR 2 (AC6, AC7)
- Tests: TC7
- [x] Full suite, and the trigger evals for `stack-python-pytorch` (below 80%, as on `main`; see the evidence in spec.md)
- Depends on: T4

## After both merge

### T6: Use it in omni_vision (needs its own approval)
- [ ] `stack_tailor.py apply --dry-run`, then `apply`, on a branch: adds the two missing stack skills to the repo
- Depends on: T5

## Coverage
| AC | Tasks |
|---|---|
| AC1 | T1, T3 |
| AC2, AC3 | T1 |
| AC4 | T1, T3 |
| AC5 | T2 |
| AC6 | T4, T5 |
| AC7 | T3, T5 |

T6 covers no AC; it makes AC6 useful in omni_vision.
