"""ledger.py: spec validation, global score, guardrails, leaderboard, status, locked test, cards."""
import json
import sys
import unittest

from helpers import LEDGER, SPEC, TempReports

sys.path.insert(0, str(LEDGER.parent))
import ledger  # noqa: E402


class ScoreTest(unittest.TestCase):
    def test_progress_is_weighted_and_capped(self):
        s = ledger.score_metrics(SPEC, {"acc": 0.75, "f1": 0.70, "latency": 100})
        # acc progress 0.5 (w 0.75), f1 progress 1.0 (w 0.25)
        self.assertAlmostEqual(s["global_score"], 0.625)
        self.assertFalse(s["targets_met"])
        s = ledger.score_metrics(SPEC, {"acc": 0.90, "f1": 0.70, "latency": 100})
        self.assertAlmostEqual(s["global_score"], 1.0)  # acc progress 2.0 capped at 1
        self.assertTrue(s["targets_met"])
        self.assertGreater(s["uncapped"], 1.0)

    def test_min_direction_and_floor(self):
        spec = {"metrics": [{"name": "err", "role": "primary", "direction": "min", "baseline": 10, "target": 5}]}
        self.assertAlmostEqual(ledger.score_metrics(spec, {"err": 7.5})["global_score"], 0.5)
        self.assertAlmostEqual(ledger.score_metrics(spec, {"err": 100})["global_score"], -1.0)

    def test_guardrail_breach_or_missing_value_disqualifies(self):
        s = ledger.score_metrics(SPEC, {"acc": 0.9, "f1": 0.8, "latency": 250})
        self.assertTrue(s["disqualified"])
        self.assertIsNone(s["global_score"])
        self.assertEqual(s["guardrail_breaches"], ["latency"])
        s = ledger.score_metrics(SPEC, {"acc": 0.9, "latency": 100})
        self.assertEqual(s["missing"], ["f1"])
        self.assertTrue(s["disqualified"])

    def test_spec_errors(self):
        self.assertEqual(ledger.spec_errors(SPEC), [])
        bad = {"metrics": [{"name": "a", "role": "primary", "direction": "max", "baseline": 0.8, "target": 0.7},
                           {"name": "b", "role": "guardrail", "direction": "min"},
                           {"name": "a", "role": "oops", "direction": "up"}]}
        errs = " | ".join(ledger.spec_errors(bad))
        for needle in ("better than baseline", "threshold", "duplicate", "role must be", "direction must be"):
            self.assertIn(needle, errs)
        self.assertIn("at least one primary", ledger.spec_errors({"metrics": [SPEC["metrics"][2]]})[0])

    def test_summarize_uses_t_interval(self):
        s = ledger.summarize([1.0, 2.0, 3.0])
        self.assertAlmostEqual(s["mean"], 2.0)
        self.assertAlmostEqual(s["ci"], 4.303 * 1.0 / 3 ** 0.5, places=3)


class LedgerCliTest(unittest.TestCase):
    def setUp(self):
        self.t = TempReports()

    def tearDown(self):
        self.t.cleanup()

    def test_log_assigns_ids_scores_and_is_append_only(self):
        r = self.t.log("--experiment", "baseline", "--seeds", "0,1,2", "--json",
                       acc="0.70,0.71,0.69", f1=0.5, latency=120)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["run_id"], "R-0001")
        self.assertAlmostEqual(out["global_score"], 0.0, places=6)
        r = self.t.log("--experiment", "E-001", "--run-id", "R-0001", acc=0.8, f1=0.7, latency=1)
        self.assertEqual(r.returncode, 2)
        self.assertIn("append-only", r.stderr)
        rec = json.loads((self.t.dir / "ledger.jsonl").read_text().splitlines()[0])
        for field in ("run_id", "experiment_id", "status", "params", "metrics", "env", "spec_hash", "git_commit"):
            self.assertIn(field, rec)
        self.assertEqual(rec["metrics"]["acc"], [0.70, 0.71, 0.69])

    def test_finished_run_needs_metrics_and_experiment_and_a_commit(self):
        self.assertIn("needs metrics", self.t.ledger("log", "--no-git", "--experiment", "E-1").stderr)
        self.assertIn("--experiment is required", self.t.log(acc=0.8, f1=0.7, latency=1).stderr)
        r = self.t.ledger("log", "--experiment", "E-1", "--metric", "acc=0.8", "--code-dir", self.t.tmp.name)
        self.assertIn("no git commit", r.stderr)
        r = self.t.ledger("log", "--experiment", "E-1", "--status", "FAILED", "--note", "OOM",
                          "--code-dir", self.t.tmp.name)
        self.assertEqual(r.returncode, 0, r.stderr)  # failed runs are logged without metrics

    def test_params_are_flattened(self):
        cfg = self.t.dir / "cfg.json"
        cfg.write_text(json.dumps({"optim": {"lr": 0.001, "betas": [0.9, 0.99]}, "seed": 3}))
        self.t.log("--experiment", "E-001", "--params-file", cfg, "--param", "model.size=small",
                   acc=0.75, f1=0.6, latency=10)
        rec = json.loads((self.t.dir / "ledger.jsonl").read_text().splitlines()[0])
        self.assertEqual(rec["params"]["optim.lr"], 0.001)
        self.assertEqual(rec["params"]["model.size"], "small")

    def test_leaderboard_ranks_and_lists_dq_last(self):
        self.t.log("--experiment", "baseline", acc=0.70, f1=0.5, latency=100)
        self.t.log("--experiment", "E-001", acc=0.78, f1=0.6, latency=100)
        self.t.log("--experiment", "E-002", acc=0.95, f1=0.9, latency=500)
        r = self.t.ledger("leaderboard", "--write")
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = [l for l in r.stdout.splitlines() if l.startswith("| ") and "run" not in l]
        self.assertTrue(rows[0].startswith("| 1 | R-0002"))
        self.assertTrue(rows[-1].startswith("| DQ | R-0003"))
        self.assertIn("latency", rows[-1])
        self.assertIn("Leaderboard", (self.t.dir / "leaderboard.md").read_text())
        board = json.loads(self.t.ledger("leaderboard", "--json").stdout)
        self.assertEqual([r["run_id"] for r in board["rows"]], ["R-0002", "R-0001"])

    def test_status_walks_continue_verify_done(self):
        self.t.log("--experiment", "baseline", acc=0.70, f1=0.5, latency=100)
        st = json.loads(self.t.ledger("status", "--json").stdout)
        self.assertEqual(st["state"], "continue")
        self.assertEqual(self.t.ledger("status", "--exit-code").returncode, 10)
        self.t.log("--experiment", "E-001", acc=0.82, f1=0.72, latency=100)
        self.assertEqual(self.t.ledger("status", "--exit-code").returncode, 14)  # verify
        # test split needs --verifies, and review + test both needed for done
        self.assertIn("--verifies", self.t.log("--experiment", "E-001", "--split", "test",
                                               acc=0.81, f1=0.71, latency=100).stderr)
        self.t.ledger("event", "review", "--run", "R-0002", "--verdict", "pass", "--reason", "review-001")
        self.assertEqual(self.t.ledger("status", "--exit-code").returncode, 14)
        r = self.t.log("--experiment", "E-001", "--split", "test", "--verifies", "R-0002",
                       acc=0.81, f1=0.71, latency=100)
        self.assertEqual(r.returncode, 0, r.stderr)
        st = json.loads(self.t.ledger("status", "--json").stdout)
        self.assertEqual(st["state"], "done", st)
        self.assertEqual(self.t.ledger("status", "--exit-code").returncode, 0)

    def test_locked_test_set_refuses_a_second_look_without_reason(self):
        self.t.log("--experiment", "E-001", acc=0.82, f1=0.72, latency=100)
        self.t.log("--experiment", "E-001", "--split", "test", "--verifies", "R-0001", acc=0.7, f1=0.6, latency=1)
        r = self.t.log("--experiment", "E-001", "--split", "test", "--verifies", "R-0001", acc=0.9, f1=0.9, latency=1)
        self.assertEqual(r.returncode, 2)
        self.assertIn("already used", r.stderr)
        r = self.t.log("--experiment", "E-001", "--split", "test", "--verifies", "R-0001",
                       "--allow-retest", "bug in eval fixed", acc=0.9, f1=0.9, latency=1)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_failed_review_blocks_done_and_escalation_wins(self):
        self.t.log("--experiment", "E-001", acc=0.82, f1=0.72, latency=100)
        self.t.ledger("event", "review", "--run", "R-0001", "--verdict", "fail", "--reason", "leak")
        self.t.log("--experiment", "E-001", "--split", "test", "--verifies", "R-0001", acc=0.81, f1=0.71, latency=1)
        self.assertEqual(json.loads(self.t.ledger("status", "--json").stdout)["state"], "verify")
        self.t.ledger("event", "escalate", "--reason", "target infeasible")
        self.assertEqual(self.t.ledger("status", "--exit-code").returncode, 13)
        self.t.ledger("event", "resume", "--reason", "human re-framed")
        self.assertEqual(self.t.ledger("status", "--exit-code").returncode, 14)

    def test_plateau_and_budget(self):
        for acc in (0.75, 0.76, 0.755, 0.758):
            self.t.log("--experiment", "E-x", acc=acc, f1=0.6, latency=10)
        st = json.loads(self.t.ledger("status", "--json").stdout)
        self.assertTrue(st["plateau"])
        self.assertEqual(st["state"], "plateau")
        spec = dict(SPEC, budget={"max_runs": 4})
        (self.t.dir / "metrics.json").write_text(json.dumps(spec))
        self.assertEqual(self.t.ledger("status", "--exit-code").returncode, 12)

    def test_noise_floor_raises_min_gain(self):
        for acc in (0.70, 0.74, 0.66):
            self.t.log("--experiment", "noise-floor", acc=acc, f1=0.5, latency=10)
        st = json.loads(self.t.ledger("status", "--json").stdout)
        self.assertGreater(st["min_gain"], 0.2)

    def test_frozen_inputs_block_logging_until_reapproved_and_rescore(self):
        self.t.log("--experiment", "baseline", acc=0.75, f1=0.6, latency=10)
        req = self.t.dir / "requirements.md"
        req.write_text("# Requirements\nR1 acc 0.8\n")
        (self.t.dir / "eval-protocol.md").write_text("# Protocol\nsplits\n")
        r = self.t.study("freeze", "--study", self.t.dir)
        self.assertEqual(r.returncode, 0, r.stderr)
        spec = json.loads((self.t.dir / "metrics.json").read_text())
        spec["metrics"][0]["target"] = 0.90
        (self.t.dir / "metrics.json").write_text(json.dumps(spec))
        r = self.t.log("--experiment", "E-1", acc=0.8, f1=0.7, latency=1)
        self.assertEqual(r.returncode, 2)
        self.assertIn("changed since it was frozen", r.stderr)
        self.assertIn("re-approval", self.t.study("freeze", "--study", self.t.dir).stderr)
        self.assertEqual(self.t.study("freeze", "--study", self.t.dir, "--reapprove", "PI: new target").returncode, 0)
        r = self.t.ledger("rescore", "--json")
        self.assertEqual(json.loads(r.stdout)["rescored"], 1)
        rec = json.loads((self.t.dir / "ledger.jsonl").read_text().splitlines()[0])
        self.assertAlmostEqual(rec["global_score"], (0.25 * 3 + 0.5) / 4, places=4)

    def test_show_is_compact(self):
        self.t.log("--experiment", "E-1", "--tag", "arm-a", acc="0.8,0.82", f1=0.7, latency=1)
        out = json.loads(self.t.ledger("show", "R-0001").stdout)
        self.assertEqual(out["metrics"]["acc"]["n"], 2)
        self.assertNotIn("env", out)


class E2eRegressionTest(unittest.TestCase):
    """Found in the first end-to-end run: smoke tests and reruns hijacked 'best', blocking done."""

    def setUp(self):
        self.t = TempReports()

    def tearDown(self):
        self.t.cleanup()

    def test_smoke_and_repro_runs_are_not_ranked_and_reruns_link_to_best(self):
        self.t.log("--experiment", "baseline", acc=0.70, f1=0.5, latency=100)
        self.t.log("--experiment", "E-001", "--tag", "smoke", acc=0.95, f1=0.95, latency=100)      # R-0002
        self.t.log("--experiment", "E-001", "--seeds", "0,1,2", acc="0.82,0.83,0.81", f1=0.72, latency=100)  # R-0003
        self.t.ledger("event", "review", "--run", "R-0003", "--verdict", "pass", "--reason", "ok")
        self.t.log("--experiment", "E-001", "--tag", "repro", "--parent", "R-0003", acc=0.84, f1=0.73, latency=100)
        st = json.loads(self.t.ledger("status", "--json").stdout)
        self.assertEqual(st["best"]["run_id"], "R-0003")
        self.assertTrue(st["reproduced"])
        self.t.log("--experiment", "E-001", "--split", "test", "--verifies", "R-0004", acc=0.81, f1=0.71, latency=1)
        st = json.loads(self.t.ledger("status", "--json").stdout)
        self.assertEqual(st["state"], "done", st)  # the test run verified the rerun of the best run
        board = self.t.ledger("leaderboard").stdout
        self.assertIn("Not ranked", board)
        self.assertNotIn("| 1 | R-0002", board)

    def test_budget_counts_seed_runs(self):
        (self.t.dir / "metrics.json").write_text(json.dumps(dict(SPEC, budget={"max_runs": 6})))
        self.t.log("--experiment", "E-1", "--seeds", "0,1,2", acc="0.7,0.71,0.72", f1=0.5, latency=1)
        st = json.loads(self.t.ledger("status", "--json").stdout)
        self.assertEqual(st["budget"]["spent"]["runs"], 3)
        self.t.log("--experiment", "E-2", "--seeds", "0,1,2", acc="0.7,0.71,0.72", f1=0.5, latency=1)
        self.assertEqual(self.t.ledger("status", "--exit-code").returncode, 12)

    def test_noise_floor_is_scaled_by_seeds_per_run(self):
        for acc in (0.70, 0.74, 0.66):
            self.t.log("--experiment", "noise-floor", acc=acc, f1=0.5, latency=10)
        self.t.log("--experiment", "E-1", "--seeds", "0,1,2,3,4,5,6,7", acc="0.75,0.75,0.75,0.75,0.75,0.75,0.75,0.75",
                   f1=0.5, latency=10)
        single = json.loads(self.t.ledger("status", "--json").stdout)["min_gain"]
        # sd of single-seed scores ≈ 0.3; with 8-seed runs the min gain is sd * sqrt(2/8) ≈ 0.15
        self.assertLess(single, 0.2)
        self.assertGreater(single, 0.1)

    def test_strict_guardrail(self):
        spec = json.loads(json.dumps(SPEC))
        spec["metrics"][2].update(threshold=5.0, strict=True)
        self.assertTrue(ledger.score_metrics(spec, {"acc": 0.9, "f1": 0.8, "latency": 5.0})["disqualified"])
        spec["metrics"][2]["strict"] = False
        self.assertFalse(ledger.score_metrics(spec, {"acc": 0.9, "f1": 0.8, "latency": 5.0})["disqualified"])


class CardTest(unittest.TestCase):
    def setUp(self):
        self.t = TempReports()
        self.tpl = (LEDGER.parent.parent.parent / "experiment-design/templates/experiment-card.md").read_text()

    def tearDown(self):
        self.t.cleanup()

    def card(self, text):
        p = self.t.dir / "experiments" / "E-001.md"
        p.write_text(text)
        return self.t.ledger("check-card", "E-001.md")

    def test_template_as_is_fails_every_required_section(self):
        r = self.card(self.tpl)
        self.assertEqual(r.returncode, 2)
        for s in ("Motivation", "Hypothesis", "Prediction", "Design", "Decision rule"):
            self.assertIn(s, r.stderr)

    def filled(self):
        text = self.tpl
        for head, body in (("## Motivation", "L-02 says warmup matters."),
                           ("## Hypothesis", "Longer warmup raises acc by 1 pt."),
                           ("## Prediction", "acc +0.01 (0 to 0.02)."),
                           ("## Design", "warmup 500 vs 2000; lr tuned per arm; 3 seeds."),
                           ("## Decision rule", "Confirm if CI excludes 0.")):
            text = text.replace(head + "\n", head + "\n" + body + "\n", 1)
        return text

    def test_card_from_before_the_training_checks_still_passes(self):   # spec 2 AC5
        old = "".join(line for line in self.filled().splitlines(True) if "Training checks" not in line)
        self.assertNotEqual(old, self.filled())
        self.assertEqual(self.card(old).returncode, 0, self.card(old).stderr)

    def test_filled_card_passes_until_a_run_finishes_without_results(self):
        self.assertEqual(self.card(self.filled()).returncode, 0, self.card(self.filled()).stderr)
        self.t.log("--experiment", "E-001", acc=0.8, f1=0.7, latency=1)
        r = self.card(self.filled())
        self.assertEqual(r.returncode, 2)
        self.assertIn("Results", r.stderr)
        done = self.filled().replace("- **Runs:** <R-NNNN, …> · **Verdict:** <confirmed | refuted | inconclusive>",
                                     "- **Runs:** R-0001 · **Verdict:** refuted")
        self.assertEqual(self.card(done).returncode, 0, self.card(done).stderr)


if __name__ == "__main__":
    unittest.main()
