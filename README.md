# researcher

A portable skill pack that teaches an AI agent to do AI research the way strong researchers do it:
turn a goal into **measurable requirements**, derive **metrics and one global score** that ranks every
run on a leaderboard, build a **trustworthy evaluation**, **study the literature**, run
**preregistered, hypothesis-driven experiments**, **analyse** them with real statistics, distil
**learnings**, run a **targeted literature study** when stuck, and **iterate until the requirements
are met**. Then it verifies the result (adversarial review, clean rerun, locked test set) and writes it up.

It uses the same structure and tooling as `software_factory` and runs in **Claude Code, OpenAI Codex,
GitHub Copilot and Gemini CLI** (open `SKILL.md` format plus `AGENTS.md`).

## How it works
```
goal ─► frame-requirements ─gate─► frame-metrics ─gate─► frame-eval-protocol ─► freeze
     ─► survey-literature (broad)
     ─► [ experiment-design ─► experiment-run ─► analyze-results ─► analyze-learnings ]*  ◄─ targeted survey
     ─► verify-research-rigor ─► verify-reproducibility (locked test) ─► report-research
```
- **One global score.** Each primary metric is scored as progress from baseline (0) to target (1);
  the weighted mean is the leaderboard score, so **1.0 means every target is met**. Guardrails
  (latency, cost, safety) disqualify a run when breached. `ledger.py` computes it; agents never do.
- **Goalposts frozen.** Requirements, metrics and the eval protocol are hash-pinned after approval.
- **Standard experiment documentation**, in four layers: a preregistered card, a run record in an
  MLflow/W&B-compatible ledger (failures included), results appended to the card, and a REFORMS-based report.
- **Machine-checked progress.** `ledger.py status` says `continue`, `plateau`, `verify`, `done`,
  `budget` or `escalated`, and both the interactive flow and the autonomous loop follow it.
- **Autonomous mode.** `research_loop.sh` is a Ralph-style loop: one hypothesis per fresh agent
  iteration, frozen inputs, and a completion promise accepted only when the ledger agrees.

## Where studies live
Documentation goes to a central tree, grouped by research purpose (code and runs stay in the project repo):
```
~/work/reports/                       # or $RESEARCH_REPORTS_DIR
  INDEX.md                            # every purpose: studies, best score, state (generated)
  <purpose>/README.md · learnings.md  # study table (generated) and the purpose's playbook
  <purpose>/<YYYY-MM-DD>-<study>/     # status.md, requirements.md, metrics.json, eval-protocol.md,
                                      # literature/, hypotheses.md, experiments/E-NNN.md,
                                      # ledger.jsonl, leaderboard.md, learnings.md, report.md
```

## Quickstart
```bash
git clone <this repo> ~/work/repos/researcher && cd ~/work/repos/researcher
scripts/install.sh --project ../my-ml-project --dry-run    # preview
scripts/install.sh --project ../my-ml-project              # copies into .claude/ and .agents/
# or everywhere for you (symlinks): scripts/install.sh --global
```
Then, in the project: `/research <goal>` (Claude Code; on Codex `$research-workflow <goal>`).
Other commands: `/frame`, `/survey`, `/iterate`, `/leaderboard`, `/critique`, `/report`, `/research-loop`.
Try it on [examples/toy-research](examples/toy-research/README.md) first: it needs no GPU.

**Listing budget.** Agents list every installed skill and command in every session. This pack uses
about 2,400 characters (skills plus commands); with `software_factory` installed globally (about
4,700) the two fit together under the ~8,000-character listing that Codex keeps and that Claude Code
keeps on 200k context windows. `install.sh` prints the combined total of every installed pack and
warns above 8,000; then install per project (`--project`) or raise `skillListingBudgetFraction`.

## Skills
| Phase | Skill | What it does |
|---|---|---|
| research | `research-workflow` | Orchestrator: study setup, gates, loop, stop rules, autonomous mode |
| frame | `frame-requirements` | Measurable requirements, constraints, budget, non-goals; approval gate |
| | `frame-metrics` | Primary / guardrail / diagnostic metrics and the global score; approval gate |
| | `frame-eval-protocol` | Splits, locked test, leakage checks, baselines, noise floor, judge calibration, freeze |
| survey | `survey-literature` | Systematic search, snowballing, evidence table, SOTA; broad and targeted modes |
| experiment | `experiment-design` | Assumptions → ranked hypotheses → preregistered card (one variable, decision rule) |
| | `experiment-run` | Smoke test, fixed budget, early abort, every run logged |
| analyze | `analyze-results` | Paired tests, CIs, clustered SE, noise floor, slices, verdict |
| | `analyze-learnings` | Learnings playbook, belief updates, refine / pivot / survey / verify / stop / escalate |
| verify | `verify-research-rigor` | Separate critic: leakage, dev overfitting, selection, baselines, gaming, bugs |
| | `verify-reproducibility` | Clean-checkout rerun, locked test set used once |
| report | `report-research` | Report with results vs requirements and a REFORMS reproducibility appendix |
| meta | `meta-research-skills` | Extend the pack correctly |

**Scripts** (stdlib Python 3.9): `study.py` (init, freeze, index), `ledger.py` (log, score,
leaderboard, status, check-card, events, rescore), `stats.py` (ci, paired, seeds, mde),
`lit_search.py` (arXiv and Semantic Scholar search and snowballing), `research_loop.sh`.

**Agents:** research-lead, requirements-analyst, literature-scout (read-only, web), experimenter,
results-analyst (read-only), research-critic (read-only), research-writer.

## Built for agents
Short descriptions (≤ 200 characters), lean skill bodies (≤ 150 lines) with detail in `references/`,
scripts for anything deterministic, compact `--json` outputs, a one-screen `status.md` to resume from,
narrow read-only subagents that return short summaries, and one owner per procedure.

## Develop
```bash
python3 scripts/validate.py && python3 scripts/sync.py && python3 -m unittest discover -s tests
python3 scripts/trigger_evals.py --skills frame-metrics,survey-literature   # model calls
```
See [docs/authoring-guide.md](docs/authoring-guide.md), [docs/workflow.md](docs/workflow.md),
[docs/sources.md](docs/sources.md) (every practice and where it comes from) and
[docs/compatibility.md](docs/compatibility.md).
