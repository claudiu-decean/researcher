# Spec 2: training checks before a full run

- **Status:** Approved (2027-01-01) · **Date:** 2027-01-01 · **Approver:** claudiu-decean
- **Design:** ./design.md (also covers the matching change in software_factory)
- The id is provisional: no GitHub issue exists yet.

## Problem
`experiment-run` step 2 puts Karpathy's recipe in one sentence: "check the loss at init is sane, overfit one batch". It does not say what to turn off, what counts as a pass, or what to do on a failure. An agent can therefore pass the smoke test with a broken training pipeline.

Example: the overfit run of omni_vision (TC47) passed on mAP 0.785, while the speed error stayed at 1.6 m/s on the samples it was trained on. One loss term may not have been learned, and no check asked about it.

The recipe is from 2019, so each step needs a check against newer guidance before it becomes a rule.

## Acceptance criteria
- AC1: When a run trains weights, `experiment-run` tells the agent to do the training checks in a fixed order before the first full run, each with a pass criterion and a next step on failure.
- AC2: The overfit check names what to turn off (augmentation, dropout, drop path, weight decay, label smoothing) and requires **every** loss term and target metric to reach its floor, not only the total.
- AC3: Each check has a checked source. Parts of the recipe that newer guidance contradicts are listed as not adopted, with the reason.
- AC4: Studies that train nothing (prompts, evals of fixed models) skip the checks and keep the present smoke test.
- AC5: The experiment card has a place for the results of the checks.
- AC6: `stack-python-pytorch` has tested, copy-ready code for loss at init, overfitting with regularization off, and samples that do not mix.
- AC7: No description changes, so the listing stays at 2,428 characters and triggering does not change.

## Non-goals
- A new skill, a new script or a framework-specific helper in this pack.
- Hyperparameter tuning advice (`experiment-design` owns it).
- Running the checks on omni_vision, or explaining its speed error.

## Evidence (2027-01-01)
- researcher: 101 tests OK; validator 0 errors, 0 warnings; listing still 2,428 characters; `dist/` unchanged. Trigger evals for `experiment-run`: 3/3 triggered, 0/2 false.
- Dry runs (TC6): the card that trains did checks 1–7 in order with a pass criterion each, and chose moving objects for the speed loss. The card that only evaluates skipped them.
- software_factory: 203 tests OK. The patterns were run on torch 2.16: 7/7 pass on a correct model. A badly scaled final layer, a transposed batch and detached features are each caught by the intended test.
- Running the patterns showed that the old overfit test failed on a correct model (10 of 50 seeds at or above the 0.05 limit). With lr 3e-2 it passes on all 50; the limit is unchanged.
- **TC7 not met for `stack-python-pytorch`:** 5/12 triggered against 6/12 on `main`, 0 false on both, with the same description. The weakness was there before: "slow on GPU" loads `verify-performance-review`, and "add tests for this model" mostly loads no skill. Fixing it needs a new description, which AC7 excludes.
