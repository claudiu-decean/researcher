"""study.py (central reports tree) and research_loop.sh (Ralph-style loop) with a fake agent."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from helpers import LEDGER, LOOP, SPEC, TempReports

FAKE_AGENT = Path(__file__).resolve().parent / "fake_agent.py"


class StudyTreeTest(unittest.TestCase):
    def setUp(self):
        self.t = TempReports()

    def tearDown(self):
        self.t.cleanup()

    def test_init_creates_purpose_study_and_templates(self):
        self.assertEqual(self.t.dir, self.t.root / "improve-accuracy" / "2026-12-30-label-smoothing")
        for f in ("status.md", "requirements.md", "metrics.json", "metrics.md", "eval-protocol.md",
                  "assumptions.md", "hypotheses.md", "learnings.md", "LOOP_PROMPT.md", "project.json"):
            self.assertTrue((self.t.dir / f).is_file(), f)
        self.assertTrue((self.t.dir / "experiments").is_dir())
        self.assertTrue((self.t.root / "improve-accuracy" / "learnings.md").is_file())
        status = (self.t.dir / "status.md").read_text()
        self.assertIn("improve-accuracy/2026-12-30-label-smoothing", status)
        self.assertNotIn("{{", status + (self.t.dir / "LOOP_PROMPT.md").read_text())
        self.assertIn(str(self.t.dir), (self.t.dir / "LOOP_PROMPT.md").read_text())

    def test_template_metrics_json_is_a_valid_spec(self):
        r = self.t.study("init", "--purpose", "Improve Accuracy", "--study", "other", "--date", "2026-12-31")
        sdir = Path(json.loads(r.stdout)["study_dir"])
        res = self.t.run(LEDGER, "check-spec", "--study", sdir)
        self.assertEqual(res.returncode, 0, res.stderr)

    def test_duplicate_study_is_refused_and_second_study_joins_purpose(self):
        r = self.t.study("init", "--purpose", "improve accuracy", "--study", "Label Smoothing")
        self.assertEqual(r.returncode, 2)
        self.assertIn("already exists", r.stderr)
        r = self.t.study("init", "--purpose", "Improve Accuracy", "--study", "mixup", "--date", "2027-01-02")
        self.assertFalse(json.loads(r.stdout)["new_purpose"])
        self.assertIn("2027-01-02-mixup", self.t.study("list").stdout)

    def test_index_writes_purpose_table_and_root_index(self):
        self.t.log("--experiment", "baseline", acc=0.75, f1=0.6, latency=10)
        r = self.t.study("index")
        self.assertEqual(r.returncode, 0, r.stderr)
        readme = (self.t.root / "improve-accuracy" / "README.md").read_text()
        self.assertIn("2026-12-30-label-smoothing", readme)
        self.assertIn("0.500", readme)
        index = (self.t.root / "INDEX.md").read_text()
        self.assertIn("[improve-accuracy](improve-accuracy/README.md)", index)
        self.t.study("index")  # idempotent: the table is replaced, not appended
        self.assertEqual((self.t.root / "improve-accuracy" / "README.md").read_text().count("| [2026-12-30-label-smoothing]"), 1)

    def test_freeze_refuses_placeholders(self):
        r = self.t.study("freeze", "--study", "improve-accuracy/2026-12-30-label-smoothing")
        self.assertEqual(r.returncode, 2)
        self.assertIn("placeholders", r.stderr)

    def test_path_and_dry_run(self):
        r = self.t.study("path", "improve-accuracy/2026-12-30-label-smoothing")
        self.assertEqual(Path(r.stdout.strip()), self.t.dir.resolve())
        r = self.t.study("init", "--purpose", "New Thing", "--study", "x", "--dry-run")
        self.assertTrue(json.loads(r.stdout)["dry_run"])
        self.assertFalse((self.t.root / "new-thing").exists())


class LoopTest(unittest.TestCase):
    def setUp(self):
        self.t = TempReports(dict(SPEC, plateau={"window": 5, "min_gain": 0.0}))
        (self.t.dir / "requirements.md").write_text("# Requirements\nR1 acc 0.8\n")
        (self.t.dir / "eval-protocol.md").write_text("# Protocol\nsplits\n")
        r = self.t.study("freeze", "--study", self.t.dir)
        self.assertEqual(r.returncode, 0, r.stderr)

    def tearDown(self):
        self.t.cleanup()

    def loop(self, mode, *args):
        env = dict(self.t.env, FAKE_AGENT_MODE=mode, FAKE_LEDGER=str(LEDGER))
        return subprocess.run(["bash", str(LOOP), "--study", str(self.t.dir),
                               "--agent-cmd", f"{sys.executable} {FAKE_AGENT}", *args],
                              capture_output=True, text=True, env=env, timeout=120)

    def records(self):
        p = self.t.dir / "ledger.jsonl"
        return p.read_text().splitlines() if p.exists() else []

    def test_stops_at_max_iterations_one_record_each(self):
        r = self.loop("progress", "--max-iterations", "3")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertEqual(len(self.records()), 3)
        self.assertTrue((self.t.dir / "loop-logs" / "iter-003.log").is_file())
        self.assertIn("reached 3 iterations", r.stdout)

    def test_stops_when_ledger_confirms_done(self):
        r = self.loop("done", "--max-iterations", "5")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("ledger state code 0", r.stdout)

    def test_unconfirmed_promise_is_ignored_and_stall_stops(self):
        r = self.loop("lie", "--max-iterations", "5", "--stall", "2")
        self.assertEqual(r.returncode, 3, r.stdout)
        self.assertIn("does not confirm", r.stdout)
        self.assertIn("without progress", r.stdout)

    def test_escalated_study_does_not_run(self):
        self.t.ledger("event", "escalate", "--reason", "needs a human")
        r = self.loop("progress", "--max-iterations", "3")
        self.assertEqual(r.returncode, 13)
        self.assertEqual(len(self.records()), 1)  # only the event

    def test_unfrozen_study_is_refused(self):
        (self.t.dir / ".frozen.json").unlink()
        r = self.loop("progress")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not frozen", r.stderr)

    def test_pinned_inputs_unchanged_after_loop(self):
        before = json.loads((self.t.dir / ".frozen.json").read_text())["hashes"]
        self.loop("progress", "--max-iterations", "2")
        res = self.t.ledger("check-spec", "--json")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(json.loads((self.t.dir / ".frozen.json").read_text())["hashes"], before)


if __name__ == "__main__":
    unittest.main()
