#!/usr/bin/env python3
"""Evaluate copy-detection options on the public IR-Plag dataset.

IR-Plag (Karnalim et al., 2019, Apache-2.0): 7 programming tasks, 467 Java files.
Each task has one original, 15 independently written solutions (negatives) and
plagiarised versions at six levels of disguise (positives).

Part 1  ranking quality (ROC-AUC) of four scores, including a logistic
        regression tested leave-one-task-out.
Part 2  operating point: one global threshold, a threshold set per task from 8
        known-independent solutions, and the same with a 60% minimum overlap
        (what BitReview ships). Per-task numbers average 500 random choices of the 8.

Usage:  python eval/evaluate.py      (about 15 s on a laptop, writes eval/results.json)
"""

from __future__ import annotations

import json
import sys
import zipfile
from collections import Counter
from difflib import SequenceMatcher
from math import sqrt
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bitreview.similarity import MIN_OVERLAP, containment, fingerprints, tokenize  # noqa: E402

DATASET = ROOT / "eval" / "data" / "IR-Plag-Dataset.zip"
TARGET_FPR = 0.05
N_REFERENCES = 8
N_DRAWS = 500
SEED = 42


def load_pairs():
    with zipfile.ZipFile(DATASET) as z:  # read in memory, nothing is extracted
        files = {
            n: z.read(n).decode("utf-8", errors="replace") for n in z.namelist() if n.endswith(".java")
        }

    originals = {p.split("/")[1]: c for p, c in files.items() if "/original/" in p}
    pairs = []
    for path, code in sorted(files.items()):
        parts = path.split("/")
        task = parts[1]
        if "/plagiarized/" in path:
            pairs.append((task, parts[3], 1, originals[task], code))
        elif "/non-plagiarized/" in path:
            pairs.append((task, "independent", 0, originals[task], code))
    return pairs


def features(a: str, b: str) -> list[float]:
    ta, tb = tokenize(a, "java"), tokenize(b, "java")
    fa, fb = fingerprints(a, "java"), fingerprints(b, "java")
    tri = lambda t: {t[i : i + 3] for i in range(len(t) - 2)}
    ca, cb = Counter(ta), Counter(tb)
    norm = sqrt(sum(v * v for v in ca.values())) * sqrt(sum(v * v for v in cb.values()))
    return [
        len(fa & fb) / len(fa | fb),
        containment(a, b, "java"),
        len(tri(ta) & tri(tb)) / len(tri(ta) | tri(tb)),
        SequenceMatcher(None, ta, tb, autojunk=False).ratio(),
        sum(v * cb[t] for t, v in ca.items()) / norm,
        min(len(ta), len(tb)) / max(len(ta), len(tb)),
    ]


def threshold_at_fpr(scores, y):
    neg = np.sort(scores[y == 0])
    allowed = int(np.floor(TARGET_FPR * len(neg)))
    return float(neg[len(neg) - allowed - 1])


def main():
    pairs = load_pairs()
    tasks = np.array([p[0] for p in pairs])
    y = np.array([p[2] for p in pairs])
    print(f"{len(pairs)} pairs: {y.sum()} plagiarised, {(y == 0).sum()} independent\n")

    X = np.array([features(p[3], p[4]) for p in pairs])
    raw = np.array([SequenceMatcher(None, p[3], p[4], autojunk=False).ratio() for p in pairs])
    win = X[:, 1]
    lr = cross_val_predict(
        make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced")),
        X, y, groups=tasks, cv=LeaveOneGroupOut(), method="predict_proba",
    )[:, 1]

    out = {"pairs": len(pairs), "plagiarised": int(y.sum()), "independent": int((y == 0).sum())}

    print("1. Ranking quality")
    out["roc_auc"] = {}
    for name, s in [("Raw text diff", raw),
                    ("Logistic regression, 6 features, leave-one-task-out", lr),
                    ("Winnowing, Jaccard", X[:, 0]),
                    ("Winnowing, containment", win)]:
        auc = float(roc_auc_score(y, s))
        out["roc_auc"][name] = round(auc, 3)
        print(f"   {name:52s} AUC {auc:.3f}")

    print("\n2. Operating point (winnowing, containment)")
    # One threshold for every task, chosen on the other six tasks.
    flag = np.zeros(len(y), dtype=bool)
    for train, test in LeaveOneGroupOut().split(X, y, tasks):
        flag[test] = win[test] > threshold_at_fpr(win[train], y[train])
    glob = {"recall": float(flag[y == 1].mean()), "false_positive_rate": float(flag[y == 0].mean())}

    def per_task_threshold(floor: float) -> dict:
        """Flag if closer to the source than all N known-independent solutions, and >= floor."""
        rng = np.random.default_rng(SEED)
        tp = fp = 0.0
        for task in sorted(set(tasks)):
            in_task = tasks == task
            s, yy = win[in_task], y[in_task]
            neg = np.where(yy == 0)[0]
            for _ in range(N_DRAWS):
                ref = rng.choice(neg, N_REFERENCES, replace=False)
                held_out = np.setdiff1d(neg, ref)
                hit = (s > s[ref].max()) & (s >= floor)
                tp += hit[yy == 1].sum() / N_DRAWS
                fp += hit[held_out].mean() * len(neg) / N_DRAWS
        return {"recall": float(tp / y.sum()), "false_positive_rate": float(fp / (y == 0).sum())}

    rows = [("One global threshold", "global_threshold", glob),
            ("Per-task threshold", "per_task_threshold", per_task_threshold(0.0)),
            ("Per-task + 60% floor (shipped)", "per_task_with_floor", per_task_threshold(MIN_OVERLAP))]
    out["operating_point"] = {}
    for name, key, m in rows:
        print(f"   {name:32s} recall {m['recall']:.2f}   false-positive rate {m['false_positive_rate']:.2f}")
        out["operating_point"][key] = {k: round(v, 3) for k, v in m.items()}

    print("\n3. Where it works and where it does not (AUC per task, winnowing)")
    out["auc_by_task"] = {}
    for task in sorted(set(tasks)):
        m = tasks == task
        auc = float(roc_auc_score(y[m], win[m]))
        out["auc_by_task"][task] = round(auc, 2)
        print(f"   {task}  {auc:.2f}")

    (ROOT / "eval" / "results.json").write_text(json.dumps(out, indent=2) + "\n")
    print("\nWrote eval/results.json")


if __name__ == "__main__":
    main()
