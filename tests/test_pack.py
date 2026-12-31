"""Pack-level rules: validator, listing and context budgets, adapters, single-owner procedures."""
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
        self.assertTrue(validate.description_warnings("a", "Use when " + "x" * 200))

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
    def test_pack_listing_fits_its_share(self):
        descs = descriptions()
        total = sum(len(n) + len(d) for n, d in descs.items())
        self.assertLessEqual(total, validate.MAX_PACK_LISTING)
        for name, desc in descs.items():
            self.assertLessEqual(len(desc), validate.WARN_DESC, name)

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
