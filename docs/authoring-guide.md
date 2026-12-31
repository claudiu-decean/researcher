# Authoring guide: writing good research skills

These rules follow the factory's authoring guide (Anthropic Agent Skills best practices, OpenAI Codex
skills, GitHub Copilot, Gemini CLI, and community practice), tightened for a pack that is listed next
to other packs. `scripts/validate.py` enforces the mechanical rules.

## 1. Portability first
- Open-spec frontmatter only: `name`, `description`, `license`, `metadata` (plus `compatibility` and
  `allowed-tools` if ever needed). Every `metadata` value is a string; write lists as `a, b` and quote
  dates (`verified: "2026-12-30"`).
- No tool-specific syntax in canonical files; `scripts/sync.py` renders agents and commands per tool.
- Paths to bundled scripts and templates are relative to the skill folder (`scripts/x.py`,
  `../other-skill/scripts/x.py`). Paths into this repo start with `<research_root>/` or `<skills-dir>/`.
  The validator checks that every script path in a SKILL.md resolves.
- Skill scripts are self-contained (stdlib Python 3.9, no imports from `scripts/`), because installed
  copies do not include `scripts/`.
- Every step runs unattended: no editors, pagers or prompts.

## 2. Descriptions decide triggering
- Third person: what it does in one clause, then "Use when / for / to …" with words users type.
- Aim for 140 characters (warning above), at most 200 (error); agents 120/160, commands 60/90; no
  angle brackets. Skills plus commands stay under 2,600 characters of names plus descriptions, so
  the pack fits beside other packs in the listing budget. Keep the words the eval prompts use.
- A "Not for" clause only for pairs in `evals/overlaps.json`.
- One owner per trigger phrase; record shared phrases in `evals/overlaps.json`, and end the other
  description with "Not for … (use owner)".

## 3. Lean bodies, progressive disclosure
- SKILL.md aims for ≤ 150 lines (validator warns above 150, fails above 250). Write only what a strong
  agent would not know: order, gates, conventions, the best practice and its sharp edges.
- Long checklists and recipes go in `references/` (one level deep; `## Contents` above 100 lines),
  linked from the step that needs them. Output skeletons go in `templates/`.
- Deterministic work (scoring, statistics, bookkeeping, API calls) goes in scripts with compact output
  (`--json` one line) and `--dry-run` where they write. Agents call scripts instead of computing.
- A procedure lives in one skill; others point to it in one line.

## 4. Shape of a skill
`When to use / when not` → `Procedure` (numbered, imperative) → `Rules` → `Definition of done`
(checklist the agent verifies). `metadata.next` names the usual next skill; `metadata.sources` lists
the checked https sources of the practice it encodes, with `metadata.verified`.

## 5. Research integrity built in
- Human gates for requirements, metrics, re-approval of frozen inputs, and escalations.
- Frozen inputs are hash-checked; the locked test set is used once; every run is logged.
- Reviewers and analysts are read-only; the critic is a separate agent from the experimenter.
- "Report negative results and unmet targets plainly." Every definition of done asks for evidence
  that the scripts actually ran.

## 6. Context engineering
- State lives in files under the study folder; `status.md` stays one screen and is the resume point.
- Noisy work (search, reading, analysis, review) goes to narrow subagents that return ≤ 30 lines.
- One loop iteration loads only the skills it needs.

## 7. Evals
Every skill has `evals/<name>.json` ([format](../evals/README.md)): ≥ 3 should-trigger prompts, a
near miss owned by another pack skill, and an expected-behaviour checklist. After changing a skill,
run `python3 scripts/trigger_evals.py --skills <name>` (≥ 80% trigger rate).
