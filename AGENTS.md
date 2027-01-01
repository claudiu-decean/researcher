# AGENTS.md: researcher

This repo **is** the researcher pack: portable skills, agent roles and commands that make an agent run
AI research like a strong researcher (requirements → metrics with one global score → eval protocol →
literature → hypothesis-driven experiments → analysis → learnings → iterate → verify → report), for
Claude Code, Codex, GitHub Copilot and Gemini CLI. Entry skill: `research-workflow`.
Same structure as `~/work/repos/software_factory`. Mostly Markdown plus stdlib-only Python and Bash.

## Commands
| Task | Command |
|---|---|
| Validate everything | `python3 scripts/validate.py` |
| Regenerate tool adapters (dist/) | `python3 scripts/sync.py` |
| Check adapters are fresh (CI) | `python3 scripts/sync.py --check` |
| Unit tests (fake HTTP, fake agent, fake claude) | `python3 -m unittest discover -s tests` |
| Measure skill triggering (model calls) | `python3 scripts/trigger_evals.py [--skills a,b]` |
| Try a study in a scratch root | `RESEARCH_REPORTS_DIR=/tmp/r python3 skills/research-workflow/scripts/study.py init --purpose "x" --study "y"` |
| Toy end-to-end project | `examples/toy-research/README.md` |

Before committing: `python3 scripts/validate.py && python3 scripts/sync.py && python3 -m unittest discover -s tests`,
then commit `dist/` together with the sources.

## Layout
- `skills/<phase>-<topic>/SKILL.md`: canonical skills (open Agent Skills format); phases: research,
  frame, survey, experiment, analyze, verify, report, meta
- `skills/*/scripts/`: `study.py` (reports tree), `ledger.py` (runs, global score, leaderboard, status),
  `stats.py` (CIs, paired tests, clustered SE, MDE), `lit_search.py` (arXiv, Semantic Scholar),
  `research_loop.sh` (autonomous loop). Self-contained: they must not import `scripts/`.
- `agents/*.md`, `commands/*.md`: canonical roles and commands; never edit `dist/` by hand
- `evals/<skill>.json`, `evals/overlaps.json` · `docs/`: workflow, authoring guide, compatibility, sources
- Study documentation is written to `~/work/reports/<purpose>/<date>-<study>/` (`$RESEARCH_REPORTS_DIR`)

## Rules
- Follow `docs/authoring-guide.md`; use the `meta-research-skills` skill to add or change skills.
- Python: stdlib only, 3.9 compatible. Bash: macOS bash 3.2 compatible.
- Every best-practice claim in a skill cites a checked https source in `metadata.sources` (+ `verified`)
  or in `docs/sources.md`.
- Use Conventional Commits.

## Flow
- Start non-trivial work with the `factory-workflow` skill (from software_factory), also for changes to
  skills and when you work from another repo. Specs live in `docs/specs/<id>/`.
- Open PRs only with `factory-github-flow`, never with `gh pr create`. Every PR gets a review by a
  separate reviewer agent before the merge; this file is the user's request for it, so do not ask again.
  If you skip a step, say so.
- If these skills are not installed, read them in `~/work/repos/software_factory/skills/`. If that is
  missing too, stop before the PR and tell the user.
