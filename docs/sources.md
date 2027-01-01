# Sources

The practices in this pack and where they come from. All links checked on 2026-12-30;
those under *Training checks* on 2027-01-01.

## Research process and autonomous research agents
| Practice | Source |
|---|---|
| Choose problems that matter, work on important problems | Hamming, *You and Your Research* — https://www.cs.virginia.edu/~robins/YouAndYourResearch.html |
| Goal-driven vs idea-driven research, keeping a notebook, incremental progress | Schulman, *An Opinionated Guide to ML Research* — http://joschu.net/blog/opinionated-guide-ml-research.html |
| Become one with the data, overfit one batch, build complexity gradually | Karpathy, *A Recipe for Training Neural Networks* — https://karpathy.github.io/2019/04/25/recipe/ |
| Fixed-budget, single-metric keep-or-discard agent loop | Karpathy, autoresearch — https://github.com/karpathy/autoresearch |
| Plain loop, pinned specs, one item per iteration, backpressure | Huntley, *Ralph Wiggum as a software engineer* — https://ghuntley.com/ralph/ ; Claude Code plugin — https://claude.com/plugins/ralph-loop |
| End-to-end AI scientist pipeline; agentic tree search over experiments | The AI Scientist — https://arxiv.org/abs/2408.06292 ; AI Scientist-v2 — https://arxiv.org/abs/2504.08066 |
| Human-in-the-loop research assistant phases (literature, experiments, report) | Agent Laboratory — https://arxiv.org/abs/2501.04227 |
| Persistent playbook, builder/critic/tester evaluation | AlphaLab — https://arxiv.org/abs/2604.08590 |
| Refine-or-pivot after failure, mistakes turned into safeguards | AutoResearchClaw — https://arxiv.org/abs/2605.20025 |
| Benchmarks of ML-engineering agents | MLE-bench — https://arxiv.org/abs/2410.07095 |
| Simple composable agent patterns, evaluator-optimizer loops | Anthropic, *Building effective agents* — https://www.anthropic.com/engineering/building-effective-agents |

## Metrics and evaluation
| Practice | Source |
|---|---|
| Eval-driven development, scoped tests, growing eval sets, judge validation | OpenAI, *Evaluation best practices* — https://developers.openai.com/api/docs/guides/evaluation-best-practices |
| Grading outcomes, multiple trials, pass^k, reading transcripts | Anthropic, *Demystifying evals for AI agents* — https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents |
| Standard errors, clustered SE, paired differences, power analysis | Miller, *Adding Error Bars to Evals* — https://arxiv.org/abs/2411.00640 ; https://www.anthropic.com/research/statistical-approach-to-model-evals |
| LLM-as-judge biases and agreement | Zheng et al., *Judging LLM-as-a-Judge* — https://arxiv.org/abs/2306.05685 |
| Eval tooling with epochs and standard errors | UK AISI Inspect — https://inspect.aisi.org.uk/ |
| Leakage taxonomy | Kapoor & Narayanan — https://arxiv.org/abs/2207.07048 |

## Experiments and statistics
| Practice | Source |
|---|---|
| Scientific / nuisance / fixed hyperparameters, incremental tuning | Google, *Deep Learning Tuning Playbook* — https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook |
| Seeds and variance in RL results | Henderson et al., *Deep RL that Matters* — https://arxiv.org/abs/1709.06560 ; Agarwal et al., *Statistical Precipice* — https://arxiv.org/abs/2108.13264 |
| Sources of variance in benchmarks | Bouthillier et al. — https://arxiv.org/abs/2103.03098 |
| Preregistration | Center for Open Science — https://www.cos.io/initiatives/prereg |
| Run tracking data models | MLflow Tracking — https://mlflow.org/docs/latest/ml/tracking/ ; W&B config — https://docs.wandb.ai/models/track/config |

## Training checks
| Practice | Source |
|---|---|
| Loss at init, overfit a tiny subset without regularisation | CS231n — https://cs231n.github.io/neural-networks-3/ |
| Check the data and overfit one batch before tuning | Hugging Face LLM course — https://huggingface.co/learn/llm-course/chapter8/4 |
| Start simple, overfit a single batch | Full Stack Deep Learning — https://fullstackdeeplearning.com/spring2021/lecture-7/ |
| `overfit_batches` | Lightning — https://lightning.ai/docs/pytorch/latest/debug/debugging_intermediate.html |
| Seeds and their limits | PyTorch — https://docs.pytorch.org/docs/stable/notes/randomness.html |
| Output bias set from the class prior | Lin et al., *Focal Loss* — https://arxiv.org/abs/1708.02002 |
| Partial-input baselines reveal shortcuts | Poliak et al. — https://arxiv.org/abs/1805.01042 |
| Batch size is not tuned for validation performance | Tuning Playbook FAQ — https://developers.google.com/machine-learning/guides/deep-learning-tuning-playbook/faq |
| Self-supervised pretraining works in vision | DINOv3 — https://arxiv.org/abs/2508.10104 |

## Literature review
| Practice | Source |
|---|---|
| Transparent search and screening counts | PRISMA — https://www.prisma-statement.org/ |
| arXiv API | https://info.arxiv.org/help/api/user-manual.html |
| Semantic Scholar Graph API | https://api.semanticscholar.org/api-docs/graph |

## Reporting and rigor
| Practice | Source |
|---|---|
| Reporting checklist for ML-based science (32 items, 8 sections) | REFORMS — https://reforms.cs.princeton.edu/ |
| Paper checklist | NeurIPS — https://neurips.cc/public/guides/PaperChecklist |
| Common failures of ML scholarship | Lipton & Steinhardt — https://arxiv.org/abs/1807.03341 |
| Model cards; datasheets | https://arxiv.org/abs/1810.03993 ; https://arxiv.org/abs/1803.09010 |

## Skill authoring
| Practice | Source |
|---|---|
| Agent Skills format | https://agentskills.io/specification |
| Skill authoring best practices | https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices ; https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills |
| Pack structure, installer, validator, trigger evals | `~/work/repos/software_factory` |
