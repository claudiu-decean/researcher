"""Pack-level rules: validator, listing and context budgets, adapters, single-owner procedures."""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import sync  # noqa: E402
import validate  # noqa: E402
from research_lib import AGENTS, md_files, read_md, reports_root, skill_dirs, slugify  # noqa: E402

SKILLS = {d.name for d in skill_dirs()}


def descriptions():
    return {d.name: read_md(d / "SKILL.md")[0]["description"] for d in skill_dirs()}


class ValidatorTest(unittest.TestCase):
    def test_repo_validates_clean(self):
        res = subprocess.run([sys.executable, str(ROOT / "scripts/validate.py")], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout)
        self.assertIn("0 errors, 0 warnings", res.stdout)

    def test_description_rules(self):
        self.assertEqual(validate.description_errors("Does it. Use to run things."), [])
        self.assertTrue(validate.description_errors("Does it. Whenever."))
        self.assertTrue(validate.description_errors("Writes <x>. Use when asked."))
        self.assertTrue(validate.description_warnings("a", "Use when " + "x" * 132))
        self.assertEqual(validate.description_warnings("a", "Use when " + "x" * 131), [])
        self.assertTrue(validate.description_errors("Use when " + "x" * 192))   # spec 1 AC1: max 200

    def test_short_agent_and_command_descriptions(self):   # spec 1 AC2
        self.assertEqual(validate.short_desc_issues("agent", "x" * 120), ([], []))
        self.assertTrue(validate.short_desc_issues("agent", "x" * 121)[1])
        self.assertTrue(validate.short_desc_issues("agent", "x" * 161)[0])
        self.assertEqual(validate.short_desc_issues("command", "x" * 60), ([], []))
        self.assertTrue(validate.short_desc_issues("command", "x" * 61)[1])
        self.assertTrue(validate.short_desc_issues("command", "x" * 91)[0])

    def test_not_for_only_for_overlap_skills(self):   # spec 1 AC1
        pairs = [{"phrase": "reproduce", "owner": "verify-reproducibility", "other": "experiment-run"}]
        self.assertEqual(validate.not_for_errors({"experiment-run": "Use to run. Not for x (use y)."}, pairs), [])
        self.assertTrue(validate.not_for_errors({"report-research": "Use to write. Not for x (use y)."}, pairs))
        self.assertTrue(validate.not_for_errors({"report-research": "Use to write. not for x (use y)."}, pairs))
        self.assertEqual(validate.not_for_errors({"report-research": "Cannot format. Use to write."}, pairs), [])

    def test_listing_counts_commands(self):   # spec 1 AC3
        self.assertEqual(validate.listing_total({"a": "xx"}, {"c": "yyy"}), 1 + 2 + 1 + 3)
        self.assertTrue(validate.listing_errors({"a": "x" * 2000}, {"c": "y" * 700}))

    def test_sources_need_https_and_a_verified_date(self):
        self.assertEqual(validate.sources_errors({}), [])
        self.assertEqual(validate.sources_errors({"sources": "https://a.org", "verified": "2026-12-30"}), [])
        errs = validate.sources_errors({"sources": "http://a.org"})
        self.assertEqual(len(errs), 2)

    def test_script_paths_resolve(self):
        wf = ROOT / "skills/research-workflow"
        self.assertEqual(validate.script_path_errors(wf, "python3 scripts/study.py and "
                                                     "../experiment-run/scripts/ledger.py"), [])
        self.assertTrue(validate.script_path_errors(wf, "python3 scripts/nope.py"))
        self.assertEqual(validate.script_path_errors(wf, "<research_root>/scripts/validate.py"), [])


class BudgetTest(unittest.TestCase):
    def test_install_reports_combined_listing_and_warns(self):   # spec 1 AC4
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp).resolve()
            other = home / ".claude/skills/other-skill"
            other.mkdir(parents=True)
            (other / "SKILL.md").write_text("---\nname: other-skill\ndescription: Other. Use for x.\n---\n")
            env = dict(os.environ, HOME=str(home))
            run = lambda: subprocess.run(["bash", str(ROOT / "scripts/install.sh"), "--global", "--tools", "claude"],
                                         capture_output=True, text=True, env=env)
            res = run()
            self.assertEqual(res.returncode, 0, res.stderr)
            line = next(l for l in res.stdout.splitlines() if l.startswith("listing:"))
            self.assertGreater(int(line.split()[1]), len("other-skill") + len("Other. Use for x."))
            self.assertNotIn("warning: the skill listing", res.stdout)
            (other / "SKILL.md").write_text("---\nname: other-skill\ndescription: " + "y" * 9000 + "\n---\n")
            res = run()
            self.assertIn("warning: the skill listing", res.stdout)
            self.assertIn("skillListingBudgetFraction", res.stdout)
            repo = home / "repo"
            repo.mkdir()
            res = subprocess.run(["bash", str(ROOT / "scripts/install.sh"), "--project", str(repo), "--tools", "claude"],
                                 capture_output=True, text=True, env=env)
            self.assertIn("Move a pack out of ~/.claude", res.stdout)
            self.assertNotIn("install.sh --project <repo>", res.stdout)

    def test_installed_listing_dedupes_and_survives_bad_files(self):
        from research_lib import installed_listing
        with tempfile.TemporaryDirectory() as tmp:
            user, proj = Path(tmp) / "u", Path(tmp) / "p"
            def skill(base, name, front):
                d = base / ".claude/skills" / name
                d.mkdir(parents=True)
                (d / "SKILL.md").write_bytes(front)
            skill(user, "shared", b"---\nname: shared\ndescription: abc\n---\n")
            skill(proj, "shared", b"---\nname: shared\ndescription: abcdefgh\n---\n")
            skill(proj, "extra", b"---\nname: extra\ndescription: d\nwhen_to_use: ww\n---\n")
            skill(proj, "broken", b"\xff\xfe not utf-8")
            (proj / ".claude/commands").mkdir(parents=True)
            (proj / ".claude/commands/go.md").write_text("---\ndescription: run\n---\nbody\n")
            expected = (len("shared") + 3) + (len("extra") + len("d ww")) + len("broken") + (len("go") + 3)
            self.assertEqual(installed_listing(user, proj), expected)
            self.assertEqual(installed_listing(Path(tmp) / "missing"), 0)

    def test_validator_summary_survives_a_skill_without_frontmatter(self):
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "repo"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", "dist", ".claude"))
            (copy / "skills/report-research/SKILL.md").write_text("no frontmatter\n")
            res = subprocess.run([sys.executable, str(copy / "scripts/validate.py")], capture_output=True, text=True)
            self.assertEqual(res.returncode, 1)
            self.assertNotIn("Traceback", res.stderr)
            self.assertIn("listing:", res.stdout)

    def test_pack_listing_fits_its_share(self):
        descs = descriptions()
        cmds = validate.front_descs(validate.COMMANDS)
        self.assertLessEqual(validate.listing_total(descs, cmds), validate.MAX_PACK_LISTING)
        for name, desc in descs.items():
            self.assertLessEqual(len(desc), validate.WARN_DESC, name)
        for kind, folder in (("agent", validate.AGENTS), ("command", validate.COMMANDS)):
            for name, desc in validate.front_descs(folder).items():
                self.assertEqual(validate.short_desc_issues(kind, desc), ([], []), name)

    def test_skill_bodies_are_lean(self):
        for d in skill_dirs():
            lines = (d / "SKILL.md").read_text().count("\n")
            self.assertLessEqual(lines, 150, d.name)

    def test_agents_preload_at_most_two_skills(self):
        for md in md_files(AGENTS):
            fm, _ = read_md(md)
            self.assertEqual(validate.agent_errors(fm, SKILLS), [], md.name)

    def test_one_owner_per_procedure(self):
        # Exact CLI details of a script are spelled out only by the skill that owns it.
        owners = {"--allow-retest": {"verify-reproducibility", "experiment-run"},
                  "snowball arXiv": {"survey-literature"},
                  "--reapprove": {"research-workflow", "frame-metrics"},
                  "research_loop.sh --study": {"research-workflow"}}
        for d in skill_dirs():
            body = read_md(d / "SKILL.md")[1]
            for needle, allowed in owners.items():
                if needle in body:
                    self.assertIn(d.name, allowed, f"{d.name} restates {needle!r}")


class TrainingChecksTest(unittest.TestCase):   # spec 2
    SKILL = ROOT / "skills/experiment-run"
    REF = SKILL / "references/training-checks.md"

    def test_smoke_step_links_the_checks_only_for_runs_that_train(self):   # AC1, AC4
        body = (self.SKILL / "SKILL.md").read_text()
        step = body.split("2. **Smoke test.**")[1].split("3. **Run**")[0]
        self.assertIn("(references/training-checks.md)", step)
        self.assertIn("trains weights", step)
        self.assertIn("Skip them if nothing is trained", " ".join(step.split()))
        self.assertIn("raining checks", body.split("## Definition of done")[1])

    def test_checks_are_ordered_with_a_pass_and_a_next_step(self):   # AC1
        rows = re.findall(r"^\| (\d) \|(.+)\|$", self.REF.read_text(), flags=re.M)
        self.assertEqual([n for n, _ in rows], list("1234567"))
        for (n, row), topic in zip(rows, ("seed", "batch", "init", "mix", "overfit", "extras", "zeroed")):
            cells = [c.strip() for c in row.split("|")]
            self.assertEqual(len(cells), 3, n)
            self.assertTrue(all(cells), n)
            self.assertIn(topic, cells[0].lower(), n)
        for n in (5, 6):   # checks 6 and 7 compare short runs, so they need a budget and a metric
            self.assertIn("short", rows[n][1])
            self.assertIn("dev metric", rows[n][1])

    def test_overfit_names_what_to_turn_off_and_checks_every_term(self):   # AC2
        text = self.REF.read_text().lower()
        extras = text.split("## extras")[1].split("## traps")[0]
        for extra in ("augmentation", "dropout", "drop path", "weight decay", "label smoothing"):
            self.assertIn(extra, extras)
        self.assertIn("every** loss term", text)

    def test_parts_not_adopted_are_listed_with_a_reason(self):   # AC3
        rejected = self.REF.read_text().split("## Not adopted")[1].split("\n## ")[0]
        self.assertIn("batch", rejected)
        self.assertIn("pretraining", rejected)

    def test_every_source_is_registered(self):   # AC3
        known = (ROOT / "docs/sources.md").read_text()
        urls = re.findall(r"https://[^\s)|,`]+", self.REF.read_text())
        self.assertGreaterEqual(len(urls), 6)
        self.assertEqual([u for u in urls if u not in known], [])

    def test_card_plans_and_records_the_checks(self):   # AC5
        card = (ROOT / "skills/experiment-design/templates/experiment-card.md").read_text()
        design, results = card.split("## Results")
        self.assertIn("**Training checks:**", design)
        self.assertIn("**Training checks outcome:**", results)
        skill = (ROOT / "skills/experiment-design/SKILL.md").read_text()
        for text in (design, skill):   # smoke runs show dev metrics, so they freeze the prediction too
            self.assertIn("frozen once the first run of any kind starts", " ".join(text.split()))


class AdapterTest(unittest.TestCase):
    def test_dist_is_fresh(self):
        res = subprocess.run([sys.executable, str(ROOT / "scripts/sync.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_read_only_roles_and_web_tools(self):
        with tempfile.TemporaryDirectory() as tmp:
            sync.render_agents(Path(tmp))
            scout = (Path(tmp) / ".claude/agents/literature-scout.md").read_text()
            critic = (Path(tmp) / ".claude/agents/research-critic.md").read_text()
            self.assertIn("tools: Read, Grep, Glob, Bash, WebSearch, WebFetch", scout)
            self.assertIn("tools: Read, Grep, Glob, Bash\n", critic)
            self.assertIn('"web"]', (Path(tmp) / ".github/agents/literature-scout.agent.md").read_text())
            self.assertIn("google_web_search", (Path(tmp) / ".gemini/agents/literature-scout.md").read_text())
            lead = (Path(tmp) / ".claude/agents/research-lead.md").read_text()
            self.assertNotIn("tools:", lead.split("\n---\n", 1)[0])

    def test_install_uninstall_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            res = subprocess.run(["bash", str(ROOT / "scripts/install.sh"), "--project", tmp, "--tools", "all"],
                                 capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertTrue((Path(tmp) / ".claude/skills/research-workflow/SKILL.md").is_file())
            self.assertTrue((Path(tmp) / ".agents/skills/frame-metrics/SKILL.md").is_file())
            self.assertTrue((Path(tmp) / ".claude/commands/research.md").is_file())
            res = subprocess.run(["bash", str(ROOT / "scripts/uninstall.sh"), "--project", tmp],
                                 capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(list(Path(tmp).iterdir()), [])


class FlowRulesTest(unittest.TestCase):   # spec 3
    def test_agents_md_has_the_flow_rules(self):
        text = " ".join((ROOT / "AGENTS.md").read_text().split())
        for needle in ("Start non-trivial work with the `factory-workflow` skill",
                       "Open PRs only with `factory-github-flow`, never with `gh pr create`",
                       "separate reviewer agent before the merge", "this file is the user's request for it",
                       "If you skip a step, say so", "stop before the PR and tell the user"):
            self.assertIn(needle, text)


class LibTest(unittest.TestCase):
    def test_reports_root_precedence(self):
        import os
        old = os.environ.pop("RESEARCH_REPORTS_DIR", None)
        try:
            self.assertEqual(reports_root(), Path("~/work/reports").expanduser())
            os.environ["RESEARCH_REPORTS_DIR"] = "/tmp/r"
            self.assertEqual(reports_root(), Path("/tmp/r"))
            self.assertEqual(reports_root("/x"), Path("/x"))
        finally:
            os.environ.pop("RESEARCH_REPORTS_DIR", None)
            if old is not None:
                os.environ["RESEARCH_REPORTS_DIR"] = old

    def test_slugify(self):
        self.assertEqual(slugify("Reduce LLM Latency!"), "reduce-llm-latency")
        self.assertEqual(slugify("***"), "study")

    def test_skill_scripts_are_self_contained(self):
        # Installed skills are copied without scripts/, so they must not import research_lib.
        for path in (ROOT / "skills").rglob("scripts/*.py"):
            self.assertNotRegex(path.read_text(), r"\bimport research_lib\b|from research_lib", str(path))


if __name__ == "__main__":
    unittest.main()
