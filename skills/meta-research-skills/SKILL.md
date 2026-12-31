---
name: meta-research-skills
description: >-
  Creates or improves skills, agents and commands in the researcher pack, with evals and the
  validator. Use for a new research skill or to improve a research skill.
license: MIT
metadata:
  phase: meta
  version: 1.0.0
  inputs: the research practice to capture, with its sources
  outputs: skills/<name>/SKILL.md (+ references, templates, scripts), evals/<name>.json
  sources: https://agentskills.io/specification, https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
  verified: "2026-12-30"
---

# Research skill authoring

`<research_root>` is this pack's checkout (`cat ~/.researcher/root` after install). Edit there, never
the installed copies. The rules are in `<research_root>/docs/authoring-guide.md`.

## Procedure
1. **Start from a real need**: 3 requests that should load the skill and 1 near miss that belongs to
   another skill. Check that no existing skill already owns the procedure; extend it instead.
2. **Name** `<phase>-<topic>`; phases: research, frame, survey, experiment, analyze, verify, report,
   meta. Lowercase and hyphens, equal to the folder name.
3. **Description** (third person, ≤ 200 characters, no angle brackets): what it does in one clause,
   then "Use when …" or "Use for …" with words users type. The pack's whole listing must stay under
   2,600 characters, because it is listed next to other packs in every session. Shared triggers go in
   `<research_root>/evals/overlaps.json`, and the other skill ends with "Not for … (use owner)".
4. **Body** from [templates/skill-template.md](templates/skill-template.md): When to use / when not →
   numbered procedure → rules → definition of done. Aim for ≤ 150 lines (hard cap 250). Only what a
   strong agent would not know: order, gates, conventions, sharp edges, and the best practice with
   its source in `metadata.sources` (checked URLs) and `metadata.verified`.
5. **Progressive disclosure:** long checklists and recipes go in `references/` (one level deep, a
   `## Contents` section above 100 lines), linked from the step that needs them. Output skeletons go in
   `templates/`. Anything deterministic (scoring, statistics, bookkeeping, API calls) goes in a stdlib
   Python 3.9 script with `--json` output and `--dry-run` where it writes.
6. **One owner per procedure.** Point to the owning skill in one line instead of restating it.
   State paths are always relative to the study folder; scripts take `--study`.
7. **Eval** `<research_root>/evals/<name>.json`: ≥ 3 should-trigger prompts, a near miss whose `expect`
   names the owning skill, and an expected-behaviour checklist.
8. **Check:** `python3 <research_root>/scripts/validate.py && python3 <research_root>/scripts/sync.py &&
   python3 -m unittest discover -s <research_root>/tests`, then
   `python3 <research_root>/scripts/trigger_evals.py --skills <name>` (≥ 80% trigger rate).

## Agents and commands
- `agents/<name>.md`: `name`, `description`, `access` (read-only | read-write), `skills` (≤ 2,
  preloaded), `skills_on_demand`; the body is the role prompt. Analysts and critics are read-only.
- `commands/<name>.md`: `description`, `argument-hint`, a body that uses `$ARGUMENTS` and names a skill.

## Definition of done
- [ ] Validator, sync and unit tests pass
- [ ] Eval written with a near miss; trigger rate ≥ 80% for the skill
- [ ] README skill table and docs/workflow.md updated if the flow changed
