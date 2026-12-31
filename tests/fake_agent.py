"""Fake agent CLI for research_loop.sh tests: reads the prompt on stdin and acts by FAKE_AGENT_MODE.

progress  log one run (score rises each call) and exit
done      log a dev run that meets targets, a passing review and a test run, then print the promise
lie       print the promise without changing anything
idle      do nothing
"""
import json
import os
import subprocess
import sys
from pathlib import Path

prompt = sys.stdin.read()
assert "ONE iteration" in prompt, "loop prompt not received"
study = os.environ["RESEARCH_STUDY"]
ledger = Path(os.environ["FAKE_LEDGER"])
mode = os.environ.get("FAKE_AGENT_MODE", "progress")


def run(*args):
    subprocess.run([sys.executable, str(ledger), *args, "--study", study], check=True, capture_output=True)


n = sum(1 for _ in open(Path(study) / "ledger.jsonl")) if (Path(study) / "ledger.jsonl").exists() else 0
if mode == "progress":
    run("log", "--no-git", "--experiment", f"E-{n:03d}", "--metric", f"acc={0.70 + 0.03 * n:.2f}",
        "--metric", "f1=0.55", "--metric", "latency=10")
elif mode == "done":
    run("log", "--no-git", "--experiment", "E-009", "--metric", "acc=0.85", "--metric", "f1=0.75",
        "--metric", "latency=10")
    best = json.loads(subprocess.run([sys.executable, str(ledger), "status", "--json", "--study", study],
                                     capture_output=True, text=True).stdout)["best"]["run_id"]
    run("event", "review", "--run", best, "--verdict", "pass", "--reason", "fake review")
    run("log", "--no-git", "--experiment", "E-009", "--split", "test", "--verifies", best,
        "--metric", "acc=0.84", "--metric", "f1=0.72", "--metric", "latency=10")
    print("all targets met\n<promise>RESEARCH_STOP</promise>")
elif mode == "lie":
    print("<promise>RESEARCH_STOP</promise>")
print("iteration finished")
