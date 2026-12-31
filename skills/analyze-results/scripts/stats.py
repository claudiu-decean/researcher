#!/usr/bin/env python3
"""Statistics for comparing runs: error bars, paired tests, clustered SE, minimum detectable effect.

Follows Miller (2024), "Adding Error Bars to Evals" (arXiv 2411.00640): report the mean with its
standard error, cluster when items are related, compare models on paired per-item differences,
and size experiments with a power analysis.

  ci FILE [--clusters C] [--bootstrap N]     mean, SE, 95% CI of one score file
  paired A B [--clusters C] [--perm N]       per-item difference B - A: mean, SE, CI, p (sign-flip), corr
  seeds "a1,a2,a3" "b1,b2,b3"                Welch t-test across seed-level results (B - A)
  mde (--sd X | --values "v1,v2,..") --n N [--paired] [--power 0.8] [--alpha 0.05]

Score files: JSON {"item_id": score} or [score, ...], JSONL {"id":..,"score":..}, or CSV/TSV lines
"id,score" (a header line is skipped). A cluster file maps item_id -> cluster id in the same formats.
Output: one compact JSON line (--text for a short sentence). Stdlib only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path


# ---------- distributions ----------
def norm_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def norm_ppf(p: float) -> float:
    lo, hi = -10.0, 10.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if norm_cdf(mid) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _betacf(a, b, x):
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    d = 1 / (d if abs(d) > 1e-30 else 1e-30)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-30 else 1e-30
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + aa / c if abs(1 + aa / c) > 1e-30 else 1e-30
        de = d * c
        h *= de
        if abs(de - 1) < 3e-14:
            break
    return h


def betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbeta) * _betacf(a, b, x) / a
    return 1 - math.exp(lbeta) * _betacf(b, a, 1 - x) / b


def t_cdf(t: float, df: float) -> float:
    x = df / (df + t * t)
    tail = 0.5 * betainc(df / 2, 0.5, x)
    return 1 - tail if t > 0 else tail


def t_ppf(p: float, df: float) -> float:
    lo, hi = -1000.0, 1000.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ---------- io ----------
def read_scores(path: str) -> dict:
    text = Path(path).read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit(f"error: {path} is empty")
    if text[0] in "[{":
        try:
            data = json.loads(text)
            if isinstance(data, list):
                return {str(i): float(v) for i, v in enumerate(data)}
            return {str(k): float(v) for k, v in data.items()}
        except ValueError:
            pass  # maybe JSONL
    out = {}
    for i, line in enumerate(text.splitlines()):
        line = line.strip()
        if not line:
            continue
        if line.startswith("{"):
            obj = json.loads(line)
            key = obj.get("id", obj.get("item_id", i))
            out[str(key)] = float(obj.get("score", obj.get("value")))
            continue
        parts = [p.strip() for p in line.replace("\t", ",").split(",")]
        try:
            if len(parts) == 1:
                out[str(i)] = float(parts[0])
            else:
                out[parts[0]] = float(parts[1])
        except ValueError:
            if i == 0:
                continue  # header
            raise SystemExit(f"error: {path}:{i + 1}: cannot read a number from {line!r}")
    return out


def read_clusters(path: "str | None") -> "dict | None":
    if not path:
        return None
    text = Path(path).read_text(encoding="utf-8").strip()
    if text.startswith("{") and "\n{" not in text:
        return {str(k): str(v) for k, v in json.loads(text).items()}
    out = {}
    for i, line in enumerate(text.splitlines()):
        if line.strip().startswith("{"):
            obj = json.loads(line)
            out[str(obj.get("id"))] = str(obj.get("cluster"))
            continue
        parts = [p.strip() for p in line.replace("\t", ",").split(",")]
        if len(parts) >= 2 and not (i == 0 and parts[0].lower() in ("id", "item_id")):
            out[parts[0]] = parts[1]
    return out


def floats(raw: str) -> list:
    return [float(x) for x in raw.replace(" ", "").split(",") if x]


# ---------- estimators ----------
def mean_se(values: list, ids: "list | None" = None, clusters: "dict | None" = None) -> tuple:
    """Mean and its standard error; cluster-robust when a cluster map is given (Miller 2024, eq. 4)."""
    n = len(values)
    if n == 0:
        raise SystemExit("error: no values")
    m = sum(values) / n
    if n == 1:
        return m, float("nan"), 1
    if clusters and ids:
        groups: dict = {}
        for v, i in zip(values, ids):
            groups.setdefault(clusters.get(i, i), []).append(v - m)
        g = len(groups)
        var = sum(sum(r) ** 2 for r in groups.values()) / (n * n)
        var *= g / (g - 1) if g > 1 else 1  # small-sample correction
        return m, math.sqrt(var), g
    var = sum((v - m) ** 2 for v in values) / (n - 1)
    return m, math.sqrt(var / n), n


def ci_from(m, se, dof) -> list:
    crit = t_ppf(0.975, dof - 1) if dof and dof < 30 and dof > 1 else 1.96
    return [m - crit * se, m + crit * se]


def bootstrap_ci(values: list, n_boot: int, seed: int = 0) -> list:
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(rng.choice(values) for _ in range(n)) / n for _ in range(n_boot))
    return [means[int(0.025 * n_boot)], means[min(n_boot - 1, int(0.975 * n_boot))]]


def r4(x):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(x, 6)


# ---------- commands ----------
def cmd_ci(a) -> dict:
    scores = read_scores(a.file)
    ids = list(scores)
    vals = [scores[i] for i in ids]
    clusters = read_clusters(a.clusters)
    m, se, dof = mean_se(vals, ids, clusters)
    out = {"n": len(vals), "mean": r4(m), "se": r4(se), "ci95": [r4(x) for x in ci_from(m, se, dof)]}
    if clusters:
        out["clusters"] = dof
        out["naive_se"] = r4(mean_se(vals)[1])
    if a.bootstrap:
        out["bootstrap_ci95"] = [r4(x) for x in bootstrap_ci(vals, a.bootstrap, a.seed)]
    return out


def cmd_paired(a) -> dict:
    sa, sb = read_scores(a.a), read_scores(a.b)
    common = [i for i in sa if i in sb]
    if len(common) < 2:
        raise SystemExit("error: fewer than 2 items in common; paired comparison needs the same items")
    dropped = len(set(sa) ^ set(sb))
    diffs = [sb[i] - sa[i] for i in common]
    clusters = read_clusters(a.clusters)
    m, se, dof = mean_se(diffs, common, clusters)
    xa, xb = [sa[i] for i in common], [sb[i] for i in common]
    ma, mb = sum(xa) / len(xa), sum(xb) / len(xb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(xa, xb))
    va, vb = sum((x - ma) ** 2 for x in xa), sum((y - mb) ** 2 for y in xb)
    corr = cov / math.sqrt(va * vb) if va > 0 and vb > 0 else None
    # sign-flip permutation test on the paired differences (flip whole clusters when clustered)
    rng = random.Random(a.seed)
    if clusters:
        groups: dict = {}
        for d, i in zip(diffs, common):
            groups.setdefault(clusters.get(i, i), []).append(d)
        units = [sum(g) for g in groups.values()]
    else:
        units = diffs
    obs = abs(sum(units))
    hits = sum(abs(sum(u if rng.random() < 0.5 else -u for u in units)) >= obs - 1e-12 for _ in range(a.perm))
    p = (hits + 1) / (a.perm + 1)
    out = {"n": len(common), "mean_a": r4(ma), "mean_b": r4(mb), "diff": r4(m), "se": r4(se),
           "ci95": [r4(x) for x in ci_from(m, se, dof)], "p_perm": round(p, 4), "corr": r4(corr),
           "z": r4(m / se) if se and se > 0 else None, "unpaired_items_dropped": dropped}
    if clusters:
        out["clusters"] = dof
    return out


def cmd_seeds(a) -> dict:
    xa, xb = floats(a.a), floats(a.b)
    if len(xa) < 2 or len(xb) < 2:
        raise SystemExit("error: need at least 2 seeds per side for a variance estimate")
    ma, mb = sum(xa) / len(xa), sum(xb) / len(xb)
    va = sum((x - ma) ** 2 for x in xa) / (len(xa) - 1)
    vb = sum((x - mb) ** 2 for x in xb) / (len(xb) - 1)
    se = math.sqrt(va / len(xa) + vb / len(xb))
    diff = mb - ma
    if se == 0:
        return {"diff": r4(diff), "se": 0.0, "p": 0.0 if diff else 1.0, "note": "zero variance"}
    df = (va / len(xa) + vb / len(xb)) ** 2 / ((va / len(xa)) ** 2 / (len(xa) - 1) + (vb / len(xb)) ** 2 / (len(xb) - 1))
    t = diff / se
    p = 2 * (1 - t_cdf(abs(t), df))
    crit = t_ppf(0.975, df)
    return {"mean_a": r4(ma), "mean_b": r4(mb), "diff": r4(diff), "se": r4(se), "df": r4(df), "t": r4(t),
            "p": round(p, 5), "ci95": [r4(diff - crit * se), r4(diff + crit * se)],
            "sd_a": r4(math.sqrt(va)), "sd_b": r4(math.sqrt(vb))}


def cmd_mde(a) -> dict:
    if a.values:
        v = floats(a.values)
        if len(v) < 2:
            raise SystemExit("error: --values needs at least 2 numbers")
        m = sum(v) / len(v)
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
    elif a.sd is not None:
        sd = a.sd
    else:
        raise SystemExit("error: give --sd or --values")
    z = norm_ppf(1 - a.alpha / 2) + norm_ppf(a.power)
    # paired: sd is the sd of per-unit differences; unpaired: two independent groups of n
    mde = z * sd * (math.sqrt(1 / a.n) if a.paired else math.sqrt(2 / a.n))
    return {"sd": r4(sd), "n": a.n, "paired": a.paired, "alpha": a.alpha, "power": a.power, "mde": r4(mde)}


def text(cmd, o) -> str:
    if cmd == "ci":
        return f"mean {o['mean']} ± {o['se']} SE, 95% CI {o['ci95']} (n={o['n']})"
    if cmd == "paired":
        sig = "significant" if o["p_perm"] < 0.05 else "not significant"
        return (f"B - A = {o['diff']} (SE {o['se']}, 95% CI {o['ci95']}, p={o['p_perm']}, {sig}; "
                f"n={o['n']}, corr {o['corr']})")
    if cmd == "seeds":
        return f"B - A = {o['diff']} (95% CI {o.get('ci95')}, p={o['p']}, Welch df={o.get('df')})"
    return f"minimum detectable effect {o['mde']} at power {o['power']}, alpha {o['alpha']} (n={o['n']}, sd={o['sd']})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", action="store_true", help="one short sentence instead of JSON")
    ap.add_argument("--seed", type=int, default=0)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("ci")
    c.add_argument("file")
    c.add_argument("--clusters")
    c.add_argument("--bootstrap", type=int, default=0)
    p = sub.add_parser("paired")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("--clusters")
    p.add_argument("--perm", type=int, default=10000)
    s = sub.add_parser("seeds")
    s.add_argument("a")
    s.add_argument("b")
    m = sub.add_parser("mde")
    m.add_argument("--sd", type=float)
    m.add_argument("--values")
    m.add_argument("--n", type=int, required=True)
    m.add_argument("--paired", action="store_true")
    m.add_argument("--power", type=float, default=0.8)
    m.add_argument("--alpha", type=float, default=0.05)
    for sp in (c, p, s, m):
        sp.add_argument("--text", action="store_true", default=argparse.SUPPRESS)
        sp.add_argument("--seed", type=int, default=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    out = {"ci": cmd_ci, "paired": cmd_paired, "seeds": cmd_seeds, "mde": cmd_mde}[a.cmd](a)
    print(text(a.cmd, out) if a.text else json.dumps(out, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
