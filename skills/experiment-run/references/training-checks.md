# Training checks

For runs that train weights. Neural network training fails silently: the code runs, the loss goes down,
and the model is still wrong. Do these checks on the card's baseline arm before the first full run, and
again when the model, loss or data pipeline changes.

Go in order, because each check relies on those before it. If one fails, stop, fix the cause and start
again from check 1. Log the attempts with `--tag smoke`. Write the outcome on the card.

| # | Check | Pass | If it fails, look at |
|---|---|---|---|
| 1 | Simplify: fix the seed, turn the extras off (see below), use a constant learning rate | Two runs give the same first losses, up to small numerical noise on a GPU | Unseeded loader workers, nondeterministic operations |
| 2 | Draw or decode one batch exactly as it enters the model, with its targets | Inputs and targets visibly match | Transforms, normalisation, coordinate frames, label order |
| 3 | Loss at init | Each loss term is near its chance value, e.g. ln(classes) for softmax | Final layer init, output bias, loss scaling |
| 4 | Samples do not mix: backpropagate from output i of a batch | The gradient is zero for every other input, and not zero for input i | Reshape or transpose, attention mask |
| 5 | Overfit 1–10 samples (at least 2 for a contrastive loss) | **Every** loss term reaches its floor and every target metric its best value, not only the total | Targets, matching, detached gradients, a term with a tiny weight, too few steps |
| 6 | Turn the extras back on, one at a time, in short runs of equal budget on the normal training data | The loss still falls, and the dev metric is not clearly worse than before this extra (a small drop from a regulariser is normal in a short run) | The extra just added |
| 7 | Baseline with the input zeroed, against the real model, both in short runs of equal budget (once per study) | The real model beats it on the dev metric | Input not used, leakage, shortcuts in the labels |

Passing check 5 is necessary, not sufficient: a wrong model can also memorise a few samples.

## Extras to turn off for checks 1–5
Augmentation, dropout, drop path, weight decay, label smoothing, learning rate decay, early stopping.
Weight averaging (EMA): evaluate the raw weights, because the average lags behind in a short run.

## Traps
- **Floor.** It is not always zero: soft targets and learned loss weights move it. Work it out first.
- **Dropout.** Set the rate to zero in the config. A loop over `nn.Dropout` modules misses
  `nn.MultiheadAttention`, which keeps its own rate. Eval mode is no substitute in check 5: it also
  changes BatchNorm.
- **BatchNorm** in train mode mixes samples by design, so run check 4 in eval mode.
- **No gradient at all in check 4** can be correct. A zero-initialised last layer blocks it: start from
  the input of that layer, or give it small random weights for this check. A frozen part that runs
  without gradients blocks it too: start from the output of that part.
- **Samples.** Choose ones that contain every target, e.g. moving objects for a speed loss. A term
  without targets passes without being tested.
- **Output bias.** For imbalanced targets, set the final bias so that the initial prediction is the
  class prior (RetinaNet uses 0.01).
- **Fine-tuning.** In check 3 the chance value applies only to newly initialised heads.
- **Discrete inputs.** Run check 4 from the embeddings. Tokens within one sequence do mix.
- **Lightning.** `overfit_batches` turns off shuffling, but not augmentation or dropout. Validation still
  reads the validation data: point it at the training samples to read the target metrics.
- **Afterwards**, rebuild the model and the optimizer. Never continue from the overfitted weights.

Adam at 3e-4 is a good start for these checks, not a rule for the experiment.

## Not adopted from the recipe
- *Smaller batches as a regulariser.* There is no convincing evidence that batch size limits the best
  validation result once the other hyperparameters are tuned for it (Tuning Playbook).
- *Unsupervised pretraining does not help vision.* Outdated since self-supervised models such as DINOv3.

## Sources
Turning off drop path, label smoothing and EMA is our inference from the advice on dropout.
- Order, loss at init, overfit one batch, zeroed input, gradient check: https://karpathy.github.io/2019/04/25/recipe/
- Loss at init, regularisation off, limits of overfitting: https://cs231n.github.io/neural-networks-3/
- Decode what enters the model, overfit one batch: https://huggingface.co/learn/llm-course/chapter8/4
- Start without regularisation, Adam at 3e-4: https://fullstackdeeplearning.com/spring2021/lecture-7/
- `overfit_batches`: https://lightning.ai/docs/pytorch/latest/debug/debugging_intermediate.html
- Limits of seeding: https://docs.pytorch.org/docs/stable/notes/randomness.html
- Output bias from the prior: https://arxiv.org/abs/1708.02002
- Partial-input baselines: https://arxiv.org/abs/1805.01042
- Constant learning rate first, batch size: https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook and https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook/faq
- Self-supervised vision: https://arxiv.org/abs/2508.10104
