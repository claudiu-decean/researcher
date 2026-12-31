---
name: frame-requirements
description: >-
  Turns a research goal into measurable requirements, constraints, budget and non-goals, then stops
  for approval. Use when starting a study or the research target is vague.
license: MIT
metadata:
  phase: frame
  version: 1.0.0
  inputs: the goal (verbatim), study folder from research-workflow
  outputs: requirements.md, status.md gate row
  next: frame-metrics
  sources: https://www.cs.virginia.edu/~robins/YouAndYourResearch.html
  verified: "2026-12-30"
---

# Frame requirements

A study succeeds or fails on its framing. The output is a short `requirements.md` in which every
requirement is measurable, so that frame-metrics can turn each one into a metric.

## When to use / when not
- Use: a new study, a vague target ("make it better"), or a goal whose constraints are unknown.
- Not: product or software features (that is a spec, not a study).

## Procedure
1. **Restate the goal** in one paragraph: who needs what, why it matters, and what changes if it works.
   Keep the user's words verbatim in the Goal field.
2. **Read context (read only):** the code repo (`project.json`), existing evals and data, the purpose's
   `learnings.md`, and earlier studies' reports under the same purpose.
3. **Ask at most 5 questions**, each with a recommended default, and only those that change targets,
   constraints or scope. Typical gaps: target number, compute budget, deadline, allowed data/models,
   deployment limits (latency, memory, cost per call).
4. **Write `requirements.md`** from the template already in the study folder:
   - Requirements table: one row per need, with a **number** in the Target column and Must/Should.
     Write qualities ("accuracy on X") and constraints ("p95 latency ≤ 300 ms on A10") as separate rows.
   - Constraints (compute, data, models, deployment), non-goals, and a one-sentence "Done means".
   - Assumptions and risks: what the framing rests on and how we would notice it is wrong.
5. **Sanity-check ambition.** Is the target plausible given known baselines? If there is no idea of the
   state of the art, say so; the broad survey will check it, and the target may be revised at the gate.
6. **Gate: human approval.** Present the requirements table and open questions in ≤ 15 lines. Do not
   start metrics or experiments until approved. Record the approval in the status gate log.

## Rubric (every answer must be yes)
- Is every requirement measurable with a number and a unit?
- Is each Must requirement testable on data we have or can build within the budget?
- Are compute, data and model constraints explicit?
- Is "done" one observable condition, not a feeling?
- Are non-goals stated, so the loop does not drift?

## Definition of done
- [ ] `requirements.md` has no `<placeholders>`; every requirement has a numeric target
- [ ] Constraints, non-goals and "Done means" are filled
- [ ] Open questions have an owner and a default
- [ ] Human approval recorded in `status.md`; phase set to "Frame metrics"
