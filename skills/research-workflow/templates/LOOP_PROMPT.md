You are running ONE iteration of an autonomous research loop for the study at:
{{study_dir}}

Use the research-workflow skill (autonomous mode). Do exactly one thing this iteration, then stop.

1. Orient (read only these): status.md, the top of hypotheses.md, learnings.md, and the output of
   `python3 {{skills_dir}}/experiment-run/scripts/ledger.py status --study {{study_dir}}`.
   requirements.md, metrics.json and eval-protocol.md are FROZEN: read them if needed, never edit them.
2. Act on the ledger state:
   - continue: take the top hypothesis -> experiment-design (card) -> experiment-run (log every run)
     -> analyze-results (verdict on the card) -> analyze-learnings (learnings, re-rank hypotheses).
   - plateau: if learnings.md has no targeted survey since the plateau began, run survey-literature in
     targeted mode and add hypotheses; otherwise record `ledger.py event escalate --reason ...`.
   - verify: run verify-research-rigor on the best run (record `ledger.py event review`), and if it
     passes, verify-reproducibility (one locked test-set run with --split test --verifies).
   - done / budget / escalated: update status.md, regenerate the leaderboard, then stop.
3. Before you finish: `ledger.py leaderboard --write`, `ledger.py check-card` on every card you touched,
   one new row in status.md's iteration log, `study.py index`.
4. If and only if `ledger.py status --exit-code` returns 0 (done), 12 (budget) or 13 (escalated), print
   <promise>RESEARCH_STOP</promise> as the last line. Never print it otherwise.

Rules: one hypothesis per iteration; never touch the locked test set except through
verify-reproducibility; log failed runs too; report problems plainly in status.md.
