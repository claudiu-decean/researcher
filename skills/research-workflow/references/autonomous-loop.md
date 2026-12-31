# Autonomous mode: the research Ralph loop

The loop applies Geoffrey Huntley's Ralph technique (a plain loop that feeds the same prompt to a fresh
agent) and Karpathy's autoresearch pattern (fixed budget, one metric, keep or discard) to a framed study.

## Preconditions
- Phases 1–4 done interactively: requirements and metrics approved, baseline and noise floor logged,
  `study.py freeze` ran, and `hypotheses.md` has ranked open hypotheses.
- The agent command can run the project's training/eval commands without prompting. Grant only what
  the experiments need (for Claude Code, e.g. `--allowedTools "Bash(python3 *),Read,Edit,Write"`).

## How each iteration works
| Ralph idea | Here |
|---|---|
| Specs pinned for the whole loop | `requirements.md`, `metrics.json`, `eval-protocol.md` (hash-checked by `ledger.py`) |
| `fix_plan.md`, one item per loop | top open row of `hypotheses.md`; one experiment per iteration |
| Fresh context | each iteration starts from `status.md`, `learnings.md`, `ledger.py status` |
| Backpressure | `ledger.py` refuses unlogged/invalid runs and a second test look; `stats.py` decides if a gain is real; the abort rule stops bad runs |
| Completion promise | `<promise>RESEARCH_STOP</promise>` only when `ledger.py status --exit-code` is 0, 12 or 13 |

## Running it
```bash
# plain loop (bash 3.2+); RESEARCH_AGENT_CMD or --agent-cmd picks the CLI
bash <skills-dir>/research-workflow/scripts/research_loop.sh --study <purpose>/<study> \
  --max-iterations 10 --max-hours 8 --agent-cmd "claude -p"
```
The agent runs in the code repo (`project_dir` in project.json, or `--cwd`), so the project's
installed skills and training commands are available. Stops on: done (exit 0), budget (12), escalated (13), the iteration or time cap, or `--stall`
iterations without a new ledger record (3). Logs: `<study>/loop-logs/iter-NNN.log`.

With the Claude Code `ralph-loop` plugin instead (same prompt, Stop-hook driven, one session):
```
/ralph-loop "$(cat <study>/LOOP_PROMPT.md)" --max-iterations 10 --completion-promise RESEARCH_STOP
```
The plugin keeps one session, so context grows; prefer the script for long studies.

## Safety rails
- Always set an iteration cap and a budget in `metrics.json` (`budget.max_runs`, GPU-hours, $).
- The promise is machine-checked: if the agent prints it but the ledger disagrees, the loop continues.
- A rigor review runs every 5 iterations and before `done`; a failed review blocks `done`.
- Review `status.md` and `learnings.md` between sessions; a human resumes an escalated study with
  `ledger.py event resume --reason "…"`.
