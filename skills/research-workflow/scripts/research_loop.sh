#!/usr/bin/env bash
# Autonomous research loop (Ralph-style): one experiment per iteration, fresh agent context each time.
#
#   research_loop.sh --study DIR|PURPOSE/STUDY [--max-iterations 10] [--max-hours 8]
#                    [--agent-cmd "claude -p"] [--cwd DIR] [--stall 2] [--dry-run]
#
# Each iteration: check `ledger.py status --exit-code`; stop on done (0), budget (12) or escalated (13);
# otherwise pipe the study's LOOP_PROMPT.md into the agent command, log its output to
# <study>/loop-logs/iter-NNN.log (the agent runs in --cwd, default: project_dir from the study's
# project.json, else the study folder, so the code repo and its installed skills are in reach), and stop when the agent prints <promise>RESEARCH_STOP</promise>,
# when --stall iterations in a row add no ledger record, or at the iteration / time cap.
# The study must be frozen first (study.py freeze): the loop never edits the pinned inputs.
# Exit: 0 done · 1 usage error · 3 stopped by a cap or a stall · 12 budget · 13 escalated (needs a human).
# Compatible with macOS bash 3.2.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
LEDGER="$HERE/../../experiment-run/scripts/ledger.py"
STUDY="" MAX_IT=10 MAX_HOURS=8 AGENT_CMD="${RESEARCH_AGENT_CMD:-claude -p}" STALL=2 DRY_RUN=0 WORKDIR=""

usage() { sed -n '2,14p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }
while [[ $# -gt 0 ]]; do
  case "$1" in
    --study) STUDY="${2:?}"; shift 2 ;;
    --max-iterations) MAX_IT="${2:?}"; shift 2 ;;
    --max-hours) MAX_HOURS="${2:?}"; shift 2 ;;
    --agent-cmd) AGENT_CMD="${2:?}"; shift 2 ;;
    --stall) STALL="${2:?}"; shift 2 ;;
    --cwd) WORKDIR="${2:?}"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage 0 ;;
    *) echo "unknown argument: $1" >&2; usage 1 ;;
  esac
done
[[ -n "$STUDY" ]] || { echo "--study is required" >&2; usage 1; }
ROOT="${RESEARCH_REPORTS_DIR:-$HOME/work/reports}"
if [[ -d "$STUDY" ]]; then DIR="$(cd "$STUDY" && pwd)"; elif [[ -d "$ROOT/$STUDY" ]]; then DIR="$(cd "$ROOT/$STUDY" && pwd)"
else echo "study not found: $STUDY" >&2; exit 1; fi
[[ -f "$DIR/LOOP_PROMPT.md" ]] || { echo "missing $DIR/LOOP_PROMPT.md (study.py init creates it)" >&2; exit 1; }
[[ -f "$DIR/.frozen.json" ]] || { echo "study is not frozen: approve the framing, then run study.py freeze" >&2; exit 1; }
python3 "$LEDGER" check-spec --study "$DIR" >/dev/null
if [[ -z "$WORKDIR" ]]; then
  WORKDIR="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("project_dir") or "")' "$DIR/project.json" 2>/dev/null || true)"
fi
[[ -n "$WORKDIR" && -d "$WORKDIR" ]] || WORKDIR="$DIR"

records() { if [[ -f "$DIR/ledger.jsonl" ]]; then grep -c . "$DIR/ledger.jsonl" || true; else echo 0; fi; }
state() { set +e; python3 "$LEDGER" status --study "$DIR" --exit-code >/dev/null 2>&1; local rc=$?; set -e; echo "$rc"; }

mkdir -p "$DIR/loop-logs"
DEADLINE=$(( $(date +%s) + MAX_HOURS * 3600 ))
stalls=0 i=0
echo "research loop: $DIR (max $MAX_IT iterations, $MAX_HOURS h, agent: $AGENT_CMD, in $WORKDIR)"
while [[ $i -lt $MAX_IT ]]; do
  i=$((i + 1))
  rc="$(state)"
  case "$rc" in
    0)  echo "done: targets met, reviewed and verified on the locked test set"; exit 0 ;;
    12) echo "stop: budget exhausted"; exit 12 ;;
    13) echo "stop: escalated, a human must decide (ledger.py status)"; exit 13 ;;
    2)  echo "stop: ledger.py status failed (spec or ledger broken)" >&2; exit 1 ;;
  esac
  if [[ $(date +%s) -ge $DEADLINE ]]; then echo "stop: time cap reached"; exit 3; fi
  log="$DIR/loop-logs/$(printf 'iter-%03d' "$i").log"
  before="$(records)"
  echo "iteration $i (state code $rc) -> $log"
  if [[ $DRY_RUN -eq 1 ]]; then echo "  [dry-run] would run: $AGENT_CMD < $DIR/LOOP_PROMPT.md"; continue; fi
  set +e
  # shellcheck disable=SC2086
  ( cd "$WORKDIR" && RESEARCH_STUDY="$DIR" $AGENT_CMD < "$DIR/LOOP_PROMPT.md" ) > "$log" 2>&1
  agent_rc=$?
  set -e
  [[ $agent_rc -eq 0 ]] || echo "  agent exited with $agent_rc (see $log)"
  after="$(records)"
  if [[ "$after" -gt "$before" ]]; then stalls=0; else stalls=$((stalls + 1)); echo "  no new ledger record ($stalls/$STALL)"; fi
  if grep -q '<promise>RESEARCH_STOP</promise>' "$log"; then
    rc="$(state)"
    echo "agent asked to stop; ledger state code $rc"
    case "$rc" in 0) exit 0 ;; 12) exit 12 ;; 13) exit 13 ;; esac
    echo "  but the ledger does not confirm a stop state: continuing (the promise is machine-checked)"
  fi
  if [[ $stalls -ge $STALL ]]; then echo "stop: $STALL iterations without progress"; exit 3; fi
done
echo "stop: reached $MAX_IT iterations"
exit 3
