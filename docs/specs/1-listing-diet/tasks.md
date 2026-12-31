# Tasks 1: listing diet

Verify: `python3 scripts/validate.py && python3 scripts/sync.py --check && python3 -m unittest discover -s tests`

## T1: Budgets and limits (AC1–AC3)
- [ ] Failing tests in `tests/test_pack.py`: description, agent and command limits; pack listing = skills + commands ≤ 2,600; agent total reported
- [ ] Implement in `scripts/validate.py`, `scripts/research_lib.py` (`installed_listing`)

## T2: Rewrite descriptions (AC1, AC2)
- [ ] 13 skill descriptions ≤ 140 characters, using each eval's prompts for trigger words
- [ ] 7 agents ≤ 120 characters; 8 commands ≤ 60 characters; `python3 scripts/sync.py`

## T3: Trigger-eval gate (AC5)
- [ ] `python3 scripts/trigger_evals.py --compare-skills-dir <main checkout>/skills --runs 3` for all 13 skills; restore words where a skill drops more than 5 points

## T4 [P]: Installer reports the combined listing (AC4)
- [ ] Integration test with a fake second pack in a temp `$HOME`; implement in `scripts/install.sh`

## T5: Verify and docs (AC6)
- [ ] Full suite; both packs installed in a temp `$HOME` report a combined listing ≤ 7,700; README and `docs/compatibility.md` numbers updated
