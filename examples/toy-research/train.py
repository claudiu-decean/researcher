#!/usr/bin/env python3
"""Toy "training run" for exercising the research pack end to end (stdlib only, runs in < 1 s).

A synthetic binary classification task. The learner is logistic regression trained by SGD; its dev
accuracy depends on the hyperparameters in a realistic way (too-high learning rate diverges, feature
crosses help, L2 helps a little, more epochs saturate), with seed noise.

  python3 train.py --lr 0.1 --epochs 5 --l2 0.0 --features linear --seed 0 --split dev --out runs/x

Writes <out>/metrics.json ({"acc", "latency_ms", "train_loss"}), <out>/scores.csv (id,score per item,
for paired tests) and <out>/config.json. --split test reads the locked test split.
"""
import argparse
import json
import math
import random
import time
from pathlib import Path


def make_data(n, seed):
    rng = random.Random(seed)
    rows = []
    for i in range(n):
        x1, x2, x3 = rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)
        logit = 3.0 * (1.2 * x1 - 0.8 * x2 + 1.5 * x1 * x2 + 0.3 * x3)
        y = 1 if rng.random() < 1 / (1 + math.exp(-logit)) else 0
        rows.append((f"item{i:04d}", (x1, x2, x3), y))
    return rows


def feats(x, kind):
    x1, x2, x3 = x
    base = [1.0, x1, x2, x3]
    if kind == "cross":
        base += [x1 * x2]
    if kind == "poly":
        base += [x1 * x2, x1 * x1, x2 * x2, x3 * x3]
    return base


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lr", type=float, default=0.1)
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--l2", type=float, default=0.0)
    ap.add_argument("--features", choices=("linear", "cross", "poly"), default="linear")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--split", choices=("dev", "test"), default="dev")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t0 = time.time()
    train = make_data(2000, seed=1)
    evald = make_data(600, seed=2 if a.split == "dev" else 3)
    rng = random.Random(a.seed)
    dim = len(feats((0, 0, 0), a.features))
    w = [rng.gauss(0, 0.1) for _ in range(dim)]
    loss = 0.0
    for _ in range(a.epochs):
        rng.shuffle(train)
        loss = 0.0
        for _, x, y in train:
            f = feats(x, a.features)
            z = max(-30.0, min(30.0, sum(wi * fi for wi, fi in zip(w, f))))
            p = 1 / (1 + math.exp(-z))
            loss += -(y * math.log(p + 1e-12) + (1 - y) * math.log(1 - p + 1e-12))
            g = p - y
            w = [wi - a.lr * (g * fi + a.l2 * wi) for wi, fi in zip(w, f)]
            if any(abs(wi) > 1e6 or math.isnan(wi) for wi in w):
                raise SystemExit("diverged: weights exploded (lower --lr)")
        loss /= len(train)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    scores = []
    for iid, x, y in evald:
        z = sum(wi * fi for wi, fi in zip(w, feats(x, a.features)))
        scores.append((iid, 1.0 if (z > 0) == (y == 1) else 0.0))
    acc = sum(s for _, s in scores) / len(scores)
    latency = 2.0 + 0.4 * dim + random.Random(a.seed + 99).random() * 0.5  # ms per item, grows with features
    metrics = {"acc": round(acc, 4), "latency_ms": round(latency, 3), "train_loss": round(loss, 4)}
    (out / "metrics.json").write_text(json.dumps(metrics) + "\n")
    (out / "scores.csv").write_text("id,score\n" + "\n".join(f"{i},{s}" for i, s in scores) + "\n")
    (out / "config.json").write_text(json.dumps(vars(a)) + "\n")
    print(json.dumps(dict(metrics, wall_seconds=round(time.time() - t0, 3))))


if __name__ == "__main__":
    main()
