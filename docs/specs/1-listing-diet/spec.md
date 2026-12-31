# Spec 1: listing diet for the researcher pack

- **Status:** Draft · **Date:** 2026-12-31 · **Approver:** claudiu-decean
- **Design:** shared with software_factory, `docs/specs/0000-listing-diet/design.md` in that repo (sources, options, decision A)

## Problem
With software_factory installed next to it, the combined skill and command listing is about 10,000 characters, above Claude Code's ~8,000 budget. This pack adds about 2,650 characters of skill descriptions, about 700 of command descriptions, and 1,224 of agent descriptions to every session. `validate.py` counts only skills (MAX_PACK_LISTING 2,600) and does not count commands or agents.

## Acceptance criteria
- AC1: Every skill description is ≤ 140 characters, in third person, with a "Use when/for/to/after/before" clause. The validator warns above 140 and errors above 200. A "Not for" clause appears only for skills in `evals/overlaps.json`.
- AC2: Every agent description is ≤ 120 characters (warn above 120, error above 160). Every command description is ≤ 60 characters (warn above 60, error above 90).
- AC3: The validator checks the pack listing as skills plus commands, ≤ 2,600 characters, and reports the agent total.
- AC4: `install.sh` prints the combined listing of every skill and command in the target folders (all packs) and warns above 8,000, naming `--project` and `skillListingBudgetFraction`.
- AC5: Paired trigger evals against the current `main` for every changed skill: the trigger rate drops by no more than 5 points (baseline 39/39 triggered, 0/26 false), and false triggers do not rise.
- AC6: README "Budget" note updated with the measured numbers.

## Non-goals
Body trimming (the largest body is 694 words, under the 900-word warning), Claude-only frontmatter, and `!` injection (deferred to a Claude-only adapter in `dist/`).
