"""Shared fixtures: a temporary reports root with a study, and script runners."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "skills/experiment-run/scripts/ledger.py"
STUDY = ROOT / "skills/research-workflow/scripts/study.py"
STATS = ROOT / "skills/analyze-results/scripts/stats.py"
LIT = ROOT / "skills/survey-literature/scripts/lit_search.py"
LOOP = ROOT / "skills/research-workflow/scripts/research_loop.sh"

SPEC = {
    "metrics": [
        {"name": "acc", "role": "primary", "direction": "max", "baseline": 0.70, "target": 0.80, "weight": 3},
        {"name": "f1", "role": "primary", "direction": "max", "baseline": 0.50, "target": 0.70, "weight": 1},
        {"name": "latency", "role": "guardrail", "direction": "min", "threshold": 200},
        {"name": "loss", "role": "diagnostic", "direction": "min"},
    ],
    "global": {"cap": 1.0, "floor": -1.0},
    "done": {"min_score": 1.0, "require_review": True, "require_test": True},
    "plateau": {"window": 2, "min_gain": 0.02},
    "budget": {"max_runs": 50},
}


class TempReports:
    """A temporary RESEARCH_REPORTS_DIR with one initialised study."""

    def __init__(self, spec=SPEC):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "reports"
        self.env = dict(os.environ, RESEARCH_REPORTS_DIR=str(self.root))
        self.env.pop("RESEARCH_STUDY", None)
        out = self.study("init", "--purpose", "Improve Accuracy", "--study", "label smoothing",
                         "--goal", "acc to 0.8", "--date", "2026-12-30")
        assert out.returncode == 0, out.stderr
        self.dir = Path(json.loads(out.stdout)["study_dir"])
        if spec is not None:
            (self.dir / "metrics.json").write_text(json.dumps(spec))

    def run(self, script, *args, cwd=None):
        return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True,
                              env=self.env, cwd=cwd or self.tmp.name)

    def study(self, *args):
        return self.run(STUDY, *args)

    def ledger(self, *args):
        return self.run(LEDGER, *args, "--study", self.dir)

    def log(self, *args, **metrics):
        flat = []
        for k, v in metrics.items():
            flat += ["--metric", f"{k}={v}"]
        return self.ledger("log", "--no-git", *args, *flat)

    def cleanup(self):
        self.tmp.cleanup()
