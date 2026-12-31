"""stats.py against closed-form values."""
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

from helpers import STATS, TempReports

sys.path.insert(0, str(STATS.parent))
import stats  # noqa: E402


class DistributionTest(unittest.TestCase):
    def test_t_and_normal_quantiles(self):
        self.assertAlmostEqual(stats.t_ppf(0.975, 4), 2.7764, places=3)
        self.assertAlmostEqual(stats.t_ppf(0.975, 30), 2.0423, places=3)
        self.assertAlmostEqual(stats.norm_ppf(0.975), 1.95996, places=4)
        self.assertAlmostEqual(stats.t_cdf(2.0, 10), 0.96331, places=4)
        self.assertAlmostEqual(stats.t_cdf(0.0, 7), 0.5, places=6)


class EstimatorTest(unittest.TestCase):
    def test_mean_se(self):
        m, se, n = stats.mean_se([1.0, 2.0, 3.0, 4.0])
        self.assertAlmostEqual(m, 2.5)
        self.assertAlmostEqual(se, math.sqrt(1.6666667 / 4), places=6)

    def test_clustered_se_is_larger_for_correlated_clusters(self):
        vals = [1, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 0]
        ids = [str(i) for i in range(12)]
        clusters = {str(i): str(i // 4) for i in range(12)}  # clusters of 4 identical-ish items
        _, naive, _ = stats.mean_se(vals)
        _, clustered, g = stats.mean_se(vals, ids, clusters)
        self.assertEqual(g, 3)
        self.assertGreater(clustered, naive)

    def test_clustered_equals_naive_like_for_singletons(self):
        vals = [0.2, 0.4, 0.9, 0.1, 0.5]
        ids = [str(i) for i in range(5)]
        _, naive, _ = stats.mean_se(vals)
        _, clustered, _ = stats.mean_se(vals, ids, {i: i for i in ids})
        self.assertAlmostEqual(naive, clustered, places=6)  # CR1 with singletons = classic SE


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def run_stats(self, *args):
        t = TempReports.__new__(TempReports)  # only for .run
        t.env, t.tmp = None, self.tmp
        res = TempReports.run(t, STATS, *args)
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout)

    def test_paired_detects_a_consistent_gain_and_drops_unpaired(self):
        a = "\n".join(f"q{i},{0.5 + 0.01 * (i % 7)}" for i in range(60))
        b = "\n".join(f"q{i},{0.55 + 0.01 * (i % 7)}" for i in range(60)) + "\nextra,1.0"
        (self.d / "a.csv").write_text("id,score\n" + a)
        (self.d / "b.csv").write_text(b)
        out = self.run_stats("paired", self.d / "a.csv", self.d / "b.csv", "--perm", "2000")
        self.assertEqual(out["n"], 60)
        self.assertAlmostEqual(out["diff"], 0.05, places=6)
        self.assertLess(out["p_perm"], 0.01)
        self.assertEqual(out["unpaired_items_dropped"], 1)

    def test_paired_no_difference_is_not_significant(self):
        vals = [0.1 * (i % 10) for i in range(40)]
        (self.d / "a.json").write_text(json.dumps(vals))
        (self.d / "b.json").write_text(json.dumps([v + (0.05 if i % 2 else -0.05) for i, v in enumerate(vals)]))
        out = self.run_stats("paired", self.d / "a.json", self.d / "b.json", "--perm", "2000")
        self.assertAlmostEqual(out["diff"], 0.0, places=9)
        self.assertGreater(out["p_perm"], 0.5)

    def test_seeds_welch_and_mde(self):
        out = self.run_stats("seeds", "0.80,0.82,0.79", "0.85,0.86,0.84")
        self.assertAlmostEqual(out["diff"], 0.046667, places=5)
        self.assertLess(out["p"], 0.05)
        out = self.run_stats("mde", "--sd", "0.01", "--n", "4")
        expected = (1.959964 + 0.841621) * 0.01 * math.sqrt(2 / 4)
        self.assertAlmostEqual(out["mde"], expected, places=4)
        out = self.run_stats("mde", "--sd", "0.01", "--n", "4", "--paired")
        self.assertAlmostEqual(out["mde"], expected / math.sqrt(2), places=4)

    def test_ci_with_clusters_and_bootstrap(self):
        (self.d / "s.jsonl").write_text("\n".join(json.dumps({"id": f"x{i}", "score": i % 2}) for i in range(20)))
        (self.d / "c.csv").write_text("\n".join(f"x{i},doc{i // 5}" for i in range(20)))
        out = self.run_stats("ci", self.d / "s.jsonl", "--clusters", self.d / "c.csv", "--bootstrap", "500")
        self.assertEqual(out["n"], 20)
        self.assertEqual(out["clusters"], 4)
        self.assertAlmostEqual(out["mean"], 0.5)
        self.assertEqual(len(out["bootstrap_ci95"]), 2)


if __name__ == "__main__":
    unittest.main()
