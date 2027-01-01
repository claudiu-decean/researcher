# Spec 0003: flow rules in AGENTS.md

- **Issue:** https://github.com/claudiu-decean/researcher/issues/3

- **Status:** Approved (2027-01-01) · **Date:** 2027-01-01 · **Approver:** claudiu-decean
- **Track:** Light; follows software_factory #27

## Problem
PR #2 was opened with `gh pr create`, without the agent review. AGENTS.md of this repo does not name the flow, so an agent that works here from another repo does not see the rule.

## Acceptance criteria
- AC1: AGENTS.md says to start non-trivial work with factory-workflow, to open PRs only through factory-github-flow, and that the agent review is requested by this file.

## Non-goals
- Changes to skills or commands of this pack.
