#!/usr/bin/env python3
"""Run ledger for one study: log runs, score them with the global metric, rank, and say how close we are.

A study folder (see research-workflow) holds metrics.json (the frozen metric spec) and ledger.jsonl
(one JSON record per line, written only by this script). Commands:

  check-spec                    validate metrics.json (and the frozen hashes, if the study is frozen)
  log [options]                 append a run record (MLflow/W&B-compatible fields); prints its score
  score <run_id>                global score and per-metric progress for one run
  leaderboard [--write]         rank dev runs (mean ± 95% CI over seeds); --write -> leaderboard.md
  status [--exit-code]          best run, distance to every target, plateau, budget, done?
  show <run_id>                 compact view of one run
  rescore                       recompute every stored score after a re-approved spec change
  check-card <E-NNN.md>         lint an experiment card (required sections; Results once a run finished)
  event <escalate|resume|review> [--run R] [--verdict pass|fail] --reason TEXT

--study DIR | PURPOSE/STUDY (relative to the reports root) | $RESEARCH_STUDY | the current folder.
--json prints one compact JSON line instead of text. Stdlib only, Python 3.9+.

status --exit-code: 0 done · 10 continue · 11 plateau · 12 budget exhausted · 13 escalated (needs a human)
· 14 dev targets met, verification pending (rigor review and/or locked test run).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

STATUSES = ("RUNNING", "FINISHED", "FAILED", "KILLED")
ROLES = ("primary", "guardrail", "diagnostic")
SPLITS = ("dev", "test")
FROZEN_FILES = ("requirements.md", "metrics.json", "eval-protocol.md")
EXIT = {"done": 0, "continue": 10, "plateau": 11, "budget": 12, "escalated": 13, "verify": 14}
EPS = 1e-9
# Two-sided 95% t critical values; larger n uses 1.96.
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262,
       10: 2.228, 12: 2.179, 15: 2.131, 20: 2.086, 30: 2.042}
# Runs with these tags are logged and shown, but never ranked as candidates (pipeline checks, reruns).
UNRANKED_TAGS = {"smoke", "harness-check", "debug", "repro"}
CARD_REQUIRED = ("Motivation", "Hypothesis", "Prediction", "Design", "Decision rule")


class LedgerError(Exception):
    pass


# ---------- locations ----------
def reports_root() -> Path:
    return Path(os.environ.get("RESEARCH_REPORTS_DIR") or "~/work/reports").expanduser()


def resolve_study(arg: "str | None") -> Path:
    raw = arg or os.environ.get("RESEARCH_STUDY")
    if raw:
        p = Path(raw).expanduser()
        for cand in (p, reports_root() / raw):
            if (cand / "metrics.json").is_file() or (cand / "status.md").is_file():
                return cand.resolve()
        raise LedgerError(f"study not found: {raw} (looked in . and {reports_root()})")
    cwd = Path.cwd()
    if (cwd / "metrics.json").is_file():
        return cwd
    raise LedgerError("no study: pass --study DIR or PURPOSE/STUDY, or set RESEARCH_STUDY")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16] if path.is_file() else ""


# ---------- spec ----------
def load_spec(study: Path) -> dict:
    path = study / "metrics.json"
    if not path.is_file():
        raise LedgerError(f"{path} not found: define metrics first (frame-metrics)")
    try:
        spec = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise LedgerError(f"metrics.json is not valid JSON: {e}")
    errs = spec_errors(spec)
    if errs:
        raise LedgerError("metrics.json: " + "; ".join(errs))
    return spec


def spec_errors(spec: dict) -> list:
    out = []
    metrics = spec.get("metrics")
    if not isinstance(metrics, list) or not metrics:
        return ["'metrics' must be a non-empty list"]
    names = set()
    primaries = 0
    for i, m in enumerate(metrics):
        name = m.get("name")
        where = f"metrics[{i}] {name or ''}".strip()
        if not name or not re.match(r"^[A-Za-z0-9_.\-/]+$", str(name)):
            out.append(f"{where}: 'name' must be a simple identifier")
        if name in names:
            out.append(f"{where}: duplicate name")
        names.add(name)
        role, direction = m.get("role"), m.get("direction")
        if role not in ROLES:
            out.append(f"{where}: role must be one of {ROLES}")
        if direction not in ("max", "min"):
            out.append(f"{where}: direction must be 'max' or 'min'")
        if role == "primary":
            primaries += 1
            b, t, w = m.get("baseline"), m.get("target"), m.get("weight", 1)
            if not all(isinstance(x, (int, float)) for x in (b, t, w)):
                out.append(f"{where}: primary metrics need numeric baseline, target and weight")
            else:
                if w <= 0:
                    out.append(f"{where}: weight must be > 0")
                if direction == "max" and not t > b or direction == "min" and not t < b:
                    out.append(f"{where}: target must be better than baseline for direction {direction}")
        if role == "guardrail" and not isinstance(m.get("threshold"), (int, float)):
            out.append(f"{where}: guardrails need a numeric threshold")
    if not primaries:
        out.append("at least one primary metric is required (it feeds the global score)")
    g = spec.get("global", {})
    cap = g.get("cap", 1.0)
    floor = g.get("floor", -1.0)
    if not (isinstance(cap, (int, float)) and isinstance(floor, (int, float)) and floor < cap):
        out.append("global.floor must be < global.cap")
    return out


def primaries(spec):
    return [m for m in spec["metrics"] if m["role"] == "primary"]


def guardrails(spec):
    return [m for m in spec["metrics"] if m["role"] == "guardrail"]


# ---------- statistics ----------
def summarize(values) -> dict:
    vals = values if isinstance(values, list) else [values]
    vals = [float(v) for v in vals if v is not None]
    n = len(vals)
    if not n:
        return {"n": 0, "mean": None, "ci": None}
    mean = sum(vals) / n
    if n < 2:
        return {"n": 1, "mean": mean, "sd": None, "ci": None}
    sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / (n - 1))
    df = n - 1
    t = next((T95[k] for k in sorted(T95) if df <= k), 1.96)
    return {"n": n, "mean": mean, "sd": sd, "ci": t * sd / math.sqrt(n)}


def guardrail_breached(m: dict, v: float) -> bool:
    """Inclusive limit by default (min: v <= threshold passes); "strict": true makes it exclusive."""
    th, strict = m["threshold"], bool(m.get("strict"))
    if m["direction"] == "max":
        return v <= th if strict else v < th
    return v >= th if strict else v > th


def score_metrics(spec: dict, means: dict) -> dict:
    """Global score: weighted mean of per-metric progress (value-baseline)/(target-baseline), each
    clipped to [floor, cap]. With cap 1.0 a score of 1.0 means every primary target is met.
    A breached guardrail (or a missing primary/guardrail value) disqualifies the run."""
    g = spec.get("global", {})
    cap, floor = g.get("cap", 1.0), g.get("floor", -1.0)
    progress, missing, breaches = {}, [], []
    total_w = sum(m.get("weight", 1) for m in primaries(spec))
    score = uncapped = 0.0
    for m in primaries(spec):
        v = means.get(m["name"])
        if v is None:
            missing.append(m["name"])
            continue
        p = (v - m["baseline"]) / (m["target"] - m["baseline"])
        progress[m["name"]] = round(p, 4)
        w = m.get("weight", 1) / total_w
        score += w * max(floor, min(cap, p))
        uncapped += w * p
    for m in guardrails(spec):
        v = means.get(m["name"])
        if v is None:
            missing.append(m["name"])
        elif guardrail_breached(m, v):
            breaches.append(m["name"])
    targets_met = not missing and all(progress.get(m["name"], -1) >= 1 - EPS for m in primaries(spec))
    dq = bool(missing or breaches)
    return {"global_score": None if dq else round(score, 4), "uncapped": round(uncapped, 4),
            "progress": progress, "guardrail_breaches": breaches, "missing": missing,
            "disqualified": dq, "targets_met": targets_met and not dq}


# ---------- ledger io ----------
def ledger_path(study: Path) -> Path:
    return study / "ledger.jsonl"


def read_ledger(study: Path) -> list:
    path = ledger_path(study)
    if not path.is_file():
        return []
    out = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                raise LedgerError(f"ledger.jsonl line {i} is not JSON; fix it by hand, never delete runs")
    return out


def runs(records):
    return [r for r in records if r.get("type", "run") == "run"]


def events(records):
    return [r for r in records if r.get("type") == "event"]


def append(study: Path, record: dict) -> None:
    with ledger_path(study).open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")


def rewrite(study: Path, records: list) -> None:
    tmp = ledger_path(study).with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in records),
                   encoding="utf-8")
    tmp.replace(ledger_path(study))


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def git_info(cwd: Path) -> tuple:
    try:
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True, text=True,
                                timeout=10).stdout.strip()
        dirty = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=cwd,
                                    capture_output=True, text=True, timeout=10).stdout.strip())
        return (commit or None, dirty if commit else None)
    except (OSError, subprocess.SubprocessError):
        return (None, None)


def flatten(d: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        else:
            out[key] = v
    return out


def parse_kv(items) -> dict:
    out = {}
    for item in items or []:
        if "=" not in item:
            raise LedgerError(f"expected key=value, got {item!r}")
        k, v = item.split("=", 1)
        out[k.strip()] = coerce(v.strip())
    return out


def coerce(v: str):
    if "," in v:
        return [coerce(x) for x in v.split(",") if x.strip()]
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    return {"true": True, "false": False}.get(v.lower(), v)


def load_json_file(path: "str | None") -> dict:
    if not path:
        return {}
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise LedgerError(f"cannot read JSON {path}: {e}")
    if not isinstance(data, dict):
        raise LedgerError(f"{path} must hold a JSON object")
    return data


def frozen_errors(study: Path) -> list:
    """The pinned control inputs (requirements, metrics, eval protocol) must match .frozen.json."""
    fz = study / ".frozen.json"
    if not fz.is_file():
        return []
    want = json.loads(fz.read_text(encoding="utf-8")).get("hashes", {})
    return [f"{name} changed since it was frozen (re-approve with study.py freeze --reapprove)"
            for name, h in want.items() if sha256(study / name) != h]


# ---------- commands ----------
def cmd_check_spec(study: Path, args) -> dict:
    spec = load_spec(study)
    errs = frozen_errors(study)
    if errs:
        raise LedgerError("; ".join(errs))
    return {"ok": True, "primary": [m["name"] for m in primaries(spec)],
            "guardrails": [m["name"] for m in guardrails(spec)], "spec_hash": sha256(study / "metrics.json"),
            "frozen": (study / ".frozen.json").is_file()}


def cmd_log(study: Path, args) -> dict:
    spec = load_spec(study)
    errs = frozen_errors(study)
    if errs:
        raise LedgerError("refusing to log: " + "; ".join(errs))
    records = read_ledger(study)
    existing = {r["run_id"] for r in runs(records)}
    run_id = args.run_id or f"R-{len(existing) + 1:04d}"
    if run_id in existing:
        raise LedgerError(f"run_id {run_id} already exists (the ledger is append-only)")
    if args.status not in STATUSES:
        raise LedgerError(f"--status must be one of {STATUSES}")
    if args.split not in SPLITS:
        raise LedgerError(f"--split must be one of {SPLITS}")
    metrics = load_json_file(args.metrics_file)
    metrics.update(parse_kv(args.metric))
    metrics = flatten(metrics)
    if args.status == "FINISHED" and not metrics:
        raise LedgerError("a FINISHED run needs metrics (--metric name=v[,v...] or --metrics-file)")
    if args.split == "test":
        if not args.verifies:
            raise LedgerError("a test-split run must name the dev run it verifies (--verifies R-NNNN)")
        if args.verifies not in existing:
            raise LedgerError(f"--verifies {args.verifies}: no such run")
        prior = [r for r in runs(records) if r.get("split") == "test" and r.get("status") == "FINISHED"]
        if prior and not args.allow_retest:
            raise LedgerError(f"the locked test set was already used by {prior[-1]['run_id']}; "
                              "a second look needs --allow-retest 'reason' (it is recorded)")
    params = flatten(load_json_file(args.params_file))
    params.update(parse_kv(args.param))
    commit, dirty = (args.git_commit, None) if args.git_commit else git_info(Path(args.code_dir or "."))
    if args.status == "FINISHED" and not commit and not args.no_git:
        raise LedgerError("no git commit found: run from the code repo, pass --code-dir, --git-commit, or --no-git")
    seeds = coerce(args.seeds) if args.seeds else []
    seeds = seeds if isinstance(seeds, list) else [seeds]
    means = {k: summarize(v)["mean"] for k, v in metrics.items()}
    scored = score_metrics(spec, means) if args.status == "FINISHED" else {}
    record = {
        "type": "run", "run_id": run_id, "experiment_id": args.experiment, "hypothesis_id": args.hypothesis,
        "parent_run_id": args.parent, "status": args.status, "split": args.split, "verifies": args.verifies,
        "start_time": args.start or now(), "end_time": args.end or (now() if args.status != "RUNNING" else None),
        "git_commit": commit, "git_dirty": dirty, "params": params, "seeds": seeds,
        "data_version": args.data_version, "env": dict({"python": platform.python_version(),
                                                         "platform": platform.platform(terse=True)},
                                                        **parse_kv(args.env)),
        "metrics": metrics, "cost": {k: v for k, v in (("gpu_hours", args.gpu_hours), ("usd", args.usd),
                                                         ("wall_seconds", args.wall_seconds)) if v is not None},
        "artifacts": args.artifact or [], "tags": args.tag or [], "notes": args.note or "",
        "spec_hash": sha256(study / "metrics.json"), "retest_reason": args.allow_retest,
        **{k: scored.get(k) for k in ("global_score", "disqualified", "targets_met")},
    }
    if not record["experiment_id"]:
        raise LedgerError("--experiment is required (E-NNN, or 'baseline' / 'noise-floor')")
    if args.dry_run:
        return {"dry_run": True, "record": record}
    append(study, record)
    return {"run_id": run_id, "status": args.status, "split": args.split, **{
        k: scored.get(k) for k in ("global_score", "disqualified", "targets_met", "guardrail_breaches",
                                   "missing", "progress")}}


def find_run(records, run_id):
    for r in runs(records):
        if r["run_id"] == run_id:
            return r
    raise LedgerError(f"no run {run_id}")


def run_view(spec, r) -> dict:
    stats = {k: summarize(v) for k, v in (r.get("metrics") or {}).items()}
    scored = score_metrics(spec, {k: s["mean"] for k, s in stats.items()}) if r.get("status") == "FINISHED" else {}
    return {"run": r, "stats": stats, "scored": scored}


def cmd_score(study, args) -> dict:
    spec = load_spec(study)
    v = run_view(spec, find_run(read_ledger(study), args.run_id))
    return {"run_id": args.run_id, **v["scored"]}


def fmt(x, nd=4):
    if x is None:
        return "-"
    return f"{x:.{nd}g}" if isinstance(x, float) else str(x)


def unranked(r) -> bool:
    return bool(UNRANKED_TAGS & set(r.get("tags") or []))


def ranked(spec, records, split="dev", include_unranked=False):
    rows = []
    for r in runs(records):
        if r.get("status") != "FINISHED" or r.get("split", "dev") != split:
            continue
        if split == "dev" and unranked(r) and not include_unranked:
            continue
        v = run_view(spec, r)
        rows.append(v)
    ok = [v for v in rows if not v["scored"]["disqualified"]]
    dq = [v for v in rows if v["scored"]["disqualified"]]
    ok.sort(key=lambda v: (-v["scored"]["global_score"], -v["scored"]["uncapped"], v["run"]["run_id"]))
    return ok, dq


def cmd_leaderboard(study, args) -> "dict | str":
    spec = load_spec(study)
    records = read_ledger(study)
    ok, dq = ranked(spec, records)
    names = [m["name"] for m in primaries(spec)] + [m["name"] for m in guardrails(spec)]
    head = "| # | run | exp | score | " + " | ".join(names) + " | seeds | tags |"
    lines = [head, "|" + "---|" * (6 + len(names))]

    def cell(v, n):
        s = v["stats"].get(n)
        if not s or s["mean"] is None:
            return "-"
        return fmt(s["mean"]) + (f" ± {fmt(s['ci'], 2)}" if s.get("ci") else "")

    for i, v in enumerate(ok, 1):
        r = v["run"]
        lines.append(f"| {i} | {r['run_id']} | {r.get('experiment_id')} | {v['scored']['global_score']:.3f} | "
                     + " | ".join(cell(v, n) for n in names) + f" | {len(r.get('seeds') or [])} | "
                     + ",".join(r.get("tags") or []) + " |")
    for v in dq:
        r = v["run"]
        why = ",".join(v["scored"]["guardrail_breaches"] + [f"missing:{m}" for m in v["scored"]["missing"]])
        lines.append(f"| DQ | {r['run_id']} | {r.get('experiment_id')} | DQ ({why}) | "
                     + " | ".join(cell(v, n) for n in names) + f" | {len(r.get('seeds') or [])} | "
                     + ",".join(r.get("tags") or []) + " |")
    all_ok, all_dq = ranked(spec, records, include_unranked=True)
    extra = [v for v in all_ok + all_dq if unranked(v["run"])]
    if extra:
        lines += ["", "Not ranked (smoke tests, harness checks, reruns):", "", "| run | exp | parent | tags | score |",
                  "|---|---|---|---|---|"]
        for v in extra:
            s = v["scored"]["global_score"]
            lines.append(f"| {v['run']['run_id']} | {v['run'].get('experiment_id')} | {v['run'].get('parent_run_id') or '-'} | "
                         f"{','.join(v['run'].get('tags') or [])} | {'DQ' if s is None else f'{s:.3f}'} |")
    test_ok, test_dq = ranked(spec, records, "test")
    if test_ok or test_dq:
        lines += ["", "Locked test set:", "", "| run | verifies | score |", "|---|---|---|"]
        for v in test_ok + test_dq:
            s = v["scored"]["global_score"]
            lines.append(f"| {v['run']['run_id']} | {v['run'].get('verifies')} | {'DQ' if s is None else f'{s:.3f}'} |")
    table = "\n".join(lines)
    if args.write:
        text = (f"# Leaderboard\n\nGenerated by ledger.py from ledger.jsonl ({now()}). Do not edit.\n"
                f"Score = weighted progress to target (1.0 = every primary target met); mean ± 95% CI over seeds.\n\n"
                f"{table}\n")
        if not args.dry_run:
            (study / "leaderboard.md").write_text(text, encoding="utf-8")
    if args.json:
        return {"rows": [{"rank": i, "run_id": v["run"]["run_id"], "score": v["scored"]["global_score"]}
                         for i, v in enumerate(ok, 1)], "disqualified": [v["run"]["run_id"] for v in dq]}
    return table


def cmd_status(study, args) -> dict:
    spec = load_spec(study)
    records = read_ledger(study)
    all_runs = runs(records)
    ok, dq = ranked(spec, records)
    out = {"study": study.name, "runs": len(all_runs), "finished_dev": len(ok) + len(dq),
           "failed": sum(r.get("status") in ("FAILED", "KILLED") for r in all_runs), "frozen_ok": not frozen_errors(study)}
    best = ok[0] if ok else None
    if best:
        out["best"] = {"run_id": best["run"]["run_id"], "experiment_id": best["run"].get("experiment_id"),
                       "score": best["scored"]["global_score"]}
        out["targets"] = {m["name"]: {"value": fmt(best["stats"].get(m["name"], {}).get("mean")),
                                      "target": m["target"], "progress": best["scored"]["progress"].get(m["name"])}
                          for m in primaries(spec)}
    # plateau: the best score has not improved by min_gain over the last `window` finished dev runs
    pl = spec.get("plateau", {})
    window, min_gain = int(pl.get("window", 3)), float(pl.get("min_gain", 0.02))
    is_floor = lambda v: v["run"].get("experiment_id") == "noise-floor" or "noise-floor" in (v["run"].get("tags") or [])  # noqa: E731
    floor_runs = [v for v in ok if is_floor(v)]
    if len(floor_runs) >= 2:
        # sd of single-seed scores; a difference of two k-seed means has sd * sqrt(2/k)
        sd = summarize([v["scored"]["global_score"] for v in floor_runs]).get("sd") or 0.0
        ks = sorted(max(1, len(v["run"].get("seeds") or [])) for v in ok if not is_floor(v)) or [1]
        k = ks[len(ks) // 2]
        min_gain = max(min_gain, sd * math.sqrt(2 / k))
    out["min_gain"] = round(min_gain, 4)
    chrono = [v for v in sorted(ok + dq, key=lambda v: v["run"].get("end_time") or "")]
    plateau = False
    if len(chrono) > window:
        before = [v["scored"]["global_score"] for v in chrono[:-window] if v["scored"]["global_score"] is not None]
        recent = [v["scored"]["global_score"] for v in chrono[-window:] if v["scored"]["global_score"] is not None]
        if before:
            plateau = (max(recent) if recent else -math.inf) < max(before) + min_gain
    out["plateau"] = plateau
    # budget
    b = spec.get("budget", {})
    # a record with N seeds is N training runs
    spent = {"runs": sum(max(1, len(r.get("seeds") or [])) for r in all_runs if r.get("status") != "RUNNING"),
             "gpu_hours": round(sum((r.get("cost") or {}).get("gpu_hours", 0) for r in all_runs), 3),
             "usd": round(sum((r.get("cost") or {}).get("usd", 0) for r in all_runs), 2)}
    over = [k for k, lim in (("runs", b.get("max_runs")), ("gpu_hours", b.get("max_gpu_hours")),
                             ("usd", b.get("max_usd"))) if lim is not None and spent[k] >= lim]
    out["budget"] = {"spent": spent, "limits": b, "exhausted": over}
    # escalation and verification
    evs = events(records)
    esc = [e for e in evs if e.get("kind") in ("escalate", "resume")]
    escalated = bool(esc) and esc[-1]["kind"] == "escalate"
    done_cfg = spec.get("done", {})
    dev_met = bool(best and best["scored"]["global_score"] >= done_cfg.get("min_score", 1.0) - EPS
                   and best["scored"]["targets_met"])
    need_review, need_test = done_cfg.get("require_review", True), done_cfg.get("require_test", True)
    reviewed = verified = reproduced = False
    if best:
        bid = best["run"]["run_id"]
        # a clean rerun of the best run (tag repro, parent = best) stands in for it in review and test
        reruns = [r for r in all_runs if r.get("parent_run_id") == bid and "repro" in (r.get("tags") or [])]
        ids = {bid} | {r["run_id"] for r in reruns}
        revs = [e for e in evs if e.get("kind") == "review" and e.get("run") in ids]
        reviewed = bool(revs) and revs[-1].get("verdict") == "pass"
        t_ok, _ = ranked(spec, records, "test")
        verified = any(v["run"].get("verifies") in ids and v["scored"]["targets_met"] for v in t_ok)
        reproduced = any(r.get("status") == "FINISHED" and score_metrics(
            spec, {k: summarize(x)["mean"] for k, x in (r.get("metrics") or {}).items()})["targets_met"] for r in reruns)
    out.update({"dev_targets_met": dev_met, "rigor_review_passed": reviewed, "reproduced": reproduced,
                "test_verified": verified, "escalated": escalated})
    if escalated:
        state = "escalated"
    elif dev_met and (reviewed or not need_review) and (verified or not need_test):
        state = "done"
    elif over:
        state = "budget"
    elif dev_met:
        state = "verify"
    elif plateau:
        state = "plateau"
    else:
        state = "continue"
    out["state"] = state
    out["next"] = {"done": "write the report (report-research)",
                   "escalated": "stop: a human must decide (see the last escalate event)",
                   "budget": "stop: budget exhausted; report what was learned",
                   "verify": "run verify-research-rigor, then verify-reproducibility on the locked test set",
                   "plateau": "targeted survey (survey-literature) or pivot; escalate if already tried",
                   "continue": "next hypothesis (experiment-design)"}[state]
    return out


def cmd_show(study, args) -> dict:
    spec = load_spec(study)
    v = run_view(spec, find_run(read_ledger(study), args.run_id))
    r = v["run"]
    keep = ("run_id", "experiment_id", "hypothesis_id", "status", "split", "verifies", "git_commit", "git_dirty",
            "seeds", "data_version", "cost", "tags", "notes", "params")
    return {**{k: r.get(k) for k in keep}, "metrics": {k: {"mean": fmt(s["mean"]), "ci": fmt(s.get("ci"), 2), "n": s["n"]}
                                                     for k, s in v["stats"].items()},
            "score": v["scored"].get("global_score"), "disqualified": v["scored"].get("disqualified")}


def cmd_rescore(study, args) -> dict:
    spec = load_spec(study)
    records = read_ledger(study)
    changed = 0
    h = sha256(study / "metrics.json")
    for r in records:
        if r.get("type", "run") != "run" or r.get("status") != "FINISHED":
            continue
        s = score_metrics(spec, {k: summarize(v)["mean"] for k, v in (r.get("metrics") or {}).items()})
        new = {k: s[k] for k in ("global_score", "disqualified", "targets_met")}
        if any(r.get(k) != v for k, v in new.items()) or r.get("spec_hash") != h:
            r.update(new, spec_hash=h)
            changed += 1
    if not args.dry_run:
        rewrite(study, records)
    return {"rescored": changed, "spec_hash": h, "dry_run": bool(args.dry_run)}


def card_sections(text: str) -> dict:
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if m:
            cur = m.group(1)
            out[cur] = []
        elif cur is not None:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def strip_placeholders(text: str) -> str:
    body = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    body = re.sub(r"<[^>\n]*>", "", body)
    body = re.sub(r"\*\*[^*\n]+:\*\*", "", body)
    return re.sub(r"\b(TODO|TBD)\b", "", body)


def filled(text: str) -> bool:
    return bool(re.search(r"[A-Za-z0-9]", strip_placeholders(text)))


def cmd_check_card(study, args) -> dict:
    path = Path(args.card)
    if not path.is_file():
        path = study / "experiments" / args.card
    if not path.is_file():
        raise LedgerError(f"card not found: {args.card}")
    sec = card_sections(path.read_text(encoding="utf-8"))
    problems = []
    for name in CARD_REQUIRED:
        key = next((k for k in sec if k.lower().startswith(name.lower())), None)
        if key is None:
            problems.append(f"missing section '## {name}'")
        elif not filled(sec[key]):
            problems.append(f"section '## {key}' is empty or a placeholder")
    exp_id = path.stem
    records = read_ledger(study) if ledger_path(study).is_file() else []
    finished = [r for r in runs(records) if r.get("experiment_id") == exp_id and r.get("status") in ("FINISHED", "FAILED", "KILLED")]
    res_key = next((k for k in sec if k.lower().startswith("results")), None)
    if finished and (res_key is None or not filled(sec[res_key])):
        problems.append(f"{len(finished)} run(s) ended for {exp_id} but '## Results' is missing or empty")
    if res_key and finished and not re.search(r"\b(confirmed|refuted|inconclusive)\b",
                                              strip_placeholders(sec[res_key]), flags=re.I):
        problems.append("Results must state the verdict (confirmed / refuted / inconclusive)")
    if problems:
        raise LedgerError(f"{path.name}: " + "; ".join(problems))
    return {"ok": True, "card": path.name, "runs": [r["run_id"] for r in finished]}


def cmd_event(study, args) -> dict:
    if args.kind == "review":
        if args.verdict not in ("pass", "fail") or not args.run:
            raise LedgerError("review needs --run R-NNNN and --verdict pass|fail")
        find_run(read_ledger(study), args.run)
    if not args.reason:
        raise LedgerError("--reason is required")
    ev = {"type": "event", "kind": args.kind, "time": now(), "reason": args.reason, "run": args.run,
          "verdict": args.verdict}
    if not args.dry_run:
        append(study, ev)
    return ev


# ---------- cli ----------
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--study", help="study folder, or PURPOSE/STUDY under the reports root")
    common.add_argument("--json", action="store_true", help="one compact JSON line")
    common.add_argument("--dry-run", action="store_true", help="compute, write nothing")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check-spec", parents=[common])
    lg = sub.add_parser("log", parents=[common])
    lg.add_argument("--experiment", help="E-NNN, baseline or noise-floor")
    lg.add_argument("--hypothesis")
    lg.add_argument("--run-id")
    lg.add_argument("--parent", help="parent run id (e.g. the baseline it is compared with)")
    lg.add_argument("--status", default="FINISHED")
    lg.add_argument("--split", default="dev")
    lg.add_argument("--verifies", help="for --split test: the dev run being verified")
    lg.add_argument("--allow-retest", help="reason for a second look at the locked test set")
    lg.add_argument("--metric", action="append", help="name=v or name=v1,v2,v3 (one value per seed)")
    lg.add_argument("--metrics-file", help="JSON object of metric -> value or list (nested keys are flattened)")
    lg.add_argument("--param", action="append", help="key=value (repeatable)")
    lg.add_argument("--params-file", help="JSON config file (flattened to dot keys)")
    lg.add_argument("--seeds")
    lg.add_argument("--data-version", help="dataset hash or version tag")
    lg.add_argument("--env", action="append", help="key=value, e.g. torch=2.9 gpu=H100")
    lg.add_argument("--code-dir", help="repo to read the git commit from (default: cwd)")
    lg.add_argument("--git-commit")
    lg.add_argument("--no-git", action="store_true", help="allow a run without a commit (not reproducible)")
    lg.add_argument("--gpu-hours", type=float)
    lg.add_argument("--usd", type=float)
    lg.add_argument("--wall-seconds", type=float)
    lg.add_argument("--artifact", action="append")
    lg.add_argument("--tag", action="append")
    lg.add_argument("--note")
    lg.add_argument("--start")
    lg.add_argument("--end")
    for name in ("score", "show"):
        p = sub.add_parser(name, parents=[common])
        p.add_argument("run_id")
    lb = sub.add_parser("leaderboard", parents=[common])
    lb.add_argument("--write", action="store_true", help="write leaderboard.md")
    st = sub.add_parser("status", parents=[common])
    st.add_argument("--exit-code", action="store_true", help="exit with the state code (see top)")
    sub.add_parser("rescore", parents=[common])
    cc = sub.add_parser("check-card", parents=[common])
    cc.add_argument("card", help="path, or E-NNN.md inside the study's experiments/")
    ev = sub.add_parser("event", parents=[common])
    ev.add_argument("kind", choices=("escalate", "resume", "review"))
    ev.add_argument("--run")
    ev.add_argument("--verdict")
    ev.add_argument("--reason")
    return ap


COMMANDS = {"check-spec": cmd_check_spec, "log": cmd_log, "score": cmd_score, "leaderboard": cmd_leaderboard,
            "status": cmd_status, "show": cmd_show, "rescore": cmd_rescore, "check-card": cmd_check_card,
            "event": cmd_event}


def render(cmd: str, out) -> str:
    if isinstance(out, str):
        return out
    if cmd == "status":
        lines = [f"state: {out['state']}  ->  {out['next']}",
                 f"runs: {out['runs']} ({out['finished_dev']} finished dev, {out['failed']} failed/killed)"
                 f"  plateau: {out['plateau']} (min gain {out['min_gain']})"]
        if out.get("best"):
            b = out["best"]
            lines.append(f"best: {b['run_id']} ({b['experiment_id']}) score {b['score']:.3f}")
            for n, t in out["targets"].items():
                lines.append(f"  {n}: {t['value']} / target {t['target']}  progress {t['progress']}")
        lines.append(f"dev targets met: {out['dev_targets_met']}  rigor review: {out['rigor_review_passed']}"
                     f"  reproduced: {out['reproduced']}  test verified: {out['test_verified']}"
                     f"  escalated: {out['escalated']}")
        sp = out["budget"]["spent"]
        lines.append(f"budget spent: {sp}  limits: {out['budget']['limits']}  exhausted: {out['budget']['exhausted']}")
        if not out["frozen_ok"]:
            lines.append("WARNING: frozen inputs changed; run ledger.py check-spec")
        return "\n".join(lines)
    return json.dumps(out, separators=(",", ":"), default=str)


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        study = Path(args.card).resolve().parent.parent if (
            args.cmd == "check-card" and not args.study and Path(args.card).is_file()
            and not (Path.cwd() / "metrics.json").is_file() and not os.environ.get("RESEARCH_STUDY")) \
            else resolve_study(args.study)
        out = COMMANDS[args.cmd](study, args)
    except LedgerError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(json.dumps(out, separators=(",", ":"), default=str) if args.json and not isinstance(out, str) else render(args.cmd, out))
    if args.cmd == "status" and args.exit_code:
        return EXIT[out["state"]]
    return 0


if __name__ == "__main__":
    sys.exit(main())
