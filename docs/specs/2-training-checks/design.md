# Design 2: training checks before a full run

- **Spec:** ./spec.md · **Status:** Approved (2027-01-01) · **Date:** 2027-01-01

## Is the recipe still valid?
Checked on 2027-01-01 against the pages below. "Karpathy only" means that none of the other pages read covers it.

| Step of the recipe | Other sources | Decision |
|---|---|---|
| Fix the seed | PyTorch [1]: same seed, same numbers, but not across devices or releases | Adopt |
| Loss at init equals chance | CS231n [2], Hugging Face course [3] | Adopt |
| Overfit one small batch | CS231n [2], Hugging Face [3], Lightning [4], Full Stack Deep Learning [5] | Adopt, as the main gate |
| Augmentation off at the start | CS231n [2], for gradient checks | Adopt |
| Dropout and weight decay off | The recipe does not say this. CS231n [2]: regularization to zero for the overfit check, dropout off for gradient checks. FSDL [5]: start without regularization | Adopt for the overfit check |
| Drop path and label smoothing off | No source; same reasoning as dropout | Adopt, marked as our inference |
| Look at the tensors that enter the model | Hugging Face [3]: decode the inputs of the model | Adopt |
| Output bias set from the class prior | RetinaNet [6]: without it, training diverged | Adopt for imbalanced targets |
| Baseline without the input | Hypothesis-only baselines [7], for language inference | Adopt, once per study |
| Gradient check that samples do not mix | Karpathy only; our prototype catches a reshape bug | Adopt |
| Constant learning rate first | Tuning Playbook [8]: constant before fancy schedules. CS231n [2] advises decay for the real training | Adopt for the checks only |
| Adam at 3e-4 | FSDL [5] agrees. Playbook [8]: use the popular optimizer for the problem type | Starting point, not a rule |
| Smaller batch as a regularizer | Playbook [8]: no convincing evidence that batch size limits the best validation result | **Do not adopt** |
| Unsupervised pretraining does not help vision | DINOv3 [9]: self-supervised, beats specialized models without fine-tuning | **Do not adopt**, outdated |

CS231n also warns that a model can overfit a tiny set and still be wrong. The overfit check is therefore necessary, not sufficient.

Limits of this check: CS231n, FSDL (2021) and RetinaNet are not new, and several pages show no date. The newest are PyTorch (November 2026) and DINOv3 (2025).

1. https://docs.pytorch.org/docs/stable/notes/randomness.html
2. https://cs231n.github.io/neural-networks-3/
3. https://huggingface.co/learn/llm-course/chapter8/4
4. https://lightning.ai/docs/pytorch/latest/debug/debugging_intermediate.html
5. https://fullstackdeeplearning.com/spring2021/lecture-7/
6. https://arxiv.org/abs/1708.02002 (read as https://ar5iv.labs.arxiv.org/html/1708.02002)
7. https://arxiv.org/abs/1805.01042
8. https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook and its `/faq`
9. https://arxiv.org/abs/2508.10104

## Options considered
| Option | Pros | Cons | Risk | Effort |
|---|---|---|---|---|
| A. A reference file linked from `experiment-run` step 2, and code in `stack-python-pytorch` | No listing cost; loaded only when a run trains; one owner each for the procedure and the code | Does not trigger by itself outside a study | Low | Small |
| B. A new skill `experiment-training-checks` | Triggers on "my model does not learn" | Uses most of the 172 characters left in the listing; overlaps `build-debugging` and `experiment-run` | Medium | Medium |
| C. A script that runs the checks | Repeatable | This pack is stdlib only and framework neutral; every project builds its model differently | High | Large |

**Decision: A.** It closes the gap without touching triggering. Outside a study, `stack-python-pytorch` covers it: its description already matches training and its evals ask for model tests. Revisit B if agents skip the checks in practice.

No ADR: the change is text, in two places, and is reverted with one commit.

## Changes in researcher
**`skills/experiment-run/references/training-checks.md`** (new, under 100 lines). Checks in order, because each one relies on those before it:

| # | Check | Pass | If it fails, look at |
|---|---|---|---|
| 1 | Seed fixed, extras off, constant learning rate | Two runs give the same first losses | Unseeded loader workers, nondeterministic operations |
| 2 | Draw the batch exactly as it enters the model, with its targets | A person can confirm that inputs and labels match | Transforms, normalization, label order |
| 3 | Loss at init | Each term is near its chance value, for example ln(classes) for softmax | Final layer init, prior bias, loss scaling |
| 4 | Samples do not mix | The gradient of output i is zero for every other input | Reshape or transpose, wrong attention mask |
| 5 | Overfit 1–10 samples | **Every** loss term and target metric reaches its floor | Targets, matching, a term with a tiny weight, detached gradients |
| 6 | Turn the extras back on, one at a time | Each one behaves as expected | The one just added |
| 7 | Baseline with the input zeroed (once per study) | The real model is clearly better | Input not used, leakage, shortcuts in the labels |

Traps to include:
- The floor is not always zero: soft targets, label smoothing and learned loss weights move it. Work it out first.
- Turn dropout off in the config. A loop over `nn.Dropout` modules misses `nn.MultiheadAttention`, which keeps its own rate (confirmed on torch 2.16).
- Do not use eval mode to turn dropout off for the overfit check: it also changes BatchNorm.
- Run check 4 in eval mode: BatchNorm in train mode mixes samples by design (confirmed).
- Choose samples that contain every target, for example moving objects for a speed loss.
- Lightning `overfit_batches` also turns off shuffling, but not augmentation or dropout.
- Rebuild the model and optimizer after the overfit check.

**Other files**
- `skills/experiment-run/SKILL.md`: step 2 links the reference when the run trains weights; one more line in the definition of done; new `sources` and `verified`; version 1.1.0.
- `skills/experiment-design/templates/experiment-card.md`: a `Training checks` line under Design for the plan (`n/a` if nothing is trained), and one under Results for the outcome. The card is frozen once the first run of any kind starts, except that the plan line may be corrected until the first full run. The outcome goes below the line.
- `docs/sources.md`, `evals/experiment-run.json` (expected behavior).
- `dist/`: run `sync.py`, and commit it if it changes.

`ledger.py check-card` is not changed: it cannot tell whether a run trains, and old cards must stay valid.

## Changes in software_factory (separate PR)
- `skills/stack-python-pytorch/references/testing-patterns.md`: add `test_loss_at_init_is_chance` and `test_samples_do_not_mix`. In the overfit pattern, set the dropout rates to zero through the config and check each loss term.
- `skills/stack-python-pytorch/SKILL.md`: extend the "Overfit one batch" bullet, and add one bullet for the two new tests.

The packs install separately, so each names the other skill without a path.

## Error handling and edge cases
- A check fails: stop, fix, and restart from check 1. Log the attempt with `--tag smoke`, which is never ranked.
- Fine-tuning: the chance value applies only to newly initialized heads.
- Frozen parts: gradients still reach the input, so check 4 works, unless the frozen part runs without gradients. Then start from its output.
- Discrete inputs (tokens): run check 4 from the embeddings. Within one sequence, tokens do mix.

## Security
No code runs from the skill and there is no new external input.

## Observability
The outcome is on the experiment card, and the smoke runs are in the ledger.

## Test approach
| ID | AC | Level | Test |
|---|---|---|---|
| TC1 | AC1, AC2 | unit | `tests/test_pack.py`: step 2 links the reference, which names the five things to turn off and says "every loss term" |
| TC2 | AC3 | unit | every https link in the reference is in `docs/sources.md` |
| TC3 | AC5 | unit | the card template has both lines; `check-card` accepts a filled card with them, and an old card without them |
| TC4 | AC7 | unit | `validate.py`: 0 errors, listing still 2,428 characters |
| TC5 | AC6 | manual | the code patterns run on real torch, and each new test fails on a planted bug |
| TC6 | AC1, AC4 | manual | two dry runs of the skill: a card that trains does the checks in order, a card that only evaluates skips them |
| TC7 | AC7 | model calls | `trigger_evals.py --skills experiment-run` and `--skills stack-python-pytorch`: at least 80% |

## Rollout and rollback
The installed skills are symlinks to the main checkouts, so a change is live in every session once it is on the checked-out branch. Work in worktrees and merge only when the tests are green. To roll back, revert the commit.

Projects that hold a copy of a stack skill get the change with `stack_tailor.py apply`.

## Risks and open questions
- More work before each study. The checks take tiny runs, and AC4 keeps them out of studies without training.
- omni_vision does not have the PyTorch skill yet: `stack_tailor.py check` reports `stack-python` and `stack-python-pytorch` as missing. Without them, AC6 has no effect there. Adding them is a separate decision (task T6).
