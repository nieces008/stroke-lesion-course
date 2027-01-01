from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

PROJECT = Path(__file__).resolve().parents[1]
DATA = PROJECT / "data"
RESULTS = PROJECT / "results"
MODELS = ["mlp", "cnn", "unet"]


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def bootstrap_ci(values, n_boot=20000, seed=42):
    v = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    n = len(v)
    means = np.array([v[rng.integers(0, n, n)].mean() for _ in range(n_boot)])
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def main():
    metrics = {m: load_json(RESULTS / f"metrics_{m}.json") for m in MODELS}
    summary = load_json(DATA / "dataset_summary.json")
    split = load_json(DATA / "splits.json")
    meta = {c["case_id"]: c for c in summary["cases"]}
    test_ids = split["test"]

    # consolidated per-case table
    rows = []
    for m in MODELS:
        for r in metrics[m]["per_case"]:
            rows.append({
                "case_id": r["case_id"], "model": m, "dice": r["dice"], "iou": r["iou"],
                "pixel_acc": r["pixel_acc"], "precision": r["precision"], "recall": r["recall"],
                "tp": r["tp"], "fp": r["fp"], "fn": r["fn"], "tn": r["tn"],
                "lesion_volume_ml": meta[r["case_id"]]["lesion_volume_ml"],
                "positive_slices": meta[r["case_id"]]["positive_slices"],
                "threshold": metrics[m]["threshold"],
            })
    pd.DataFrame(rows).to_csv(RESULTS / "per_case_metrics.csv", index=False, encoding="utf-8-sig")

    # paired comparisons
    comparisons = []
    for a, b in [("unet", "cnn"), ("unet", "mlp"), ("cnn", "mlp")]:
        da = {r["case_id"]: r["dice"] for r in metrics[a]["per_case"]}
        db = {r["case_id"]: r["dice"] for r in metrics[b]["per_case"]}
        ids = [cid for cid in test_ids if cid in da and cid in db]
        diffs = np.array([da[cid] - db[cid] for cid in ids], dtype=float)
        wins = int((diffs > 1e-9).sum()); losses = int((diffs < -1e-9).sum()); ties = len(diffs) - wins - losses
        try:
            p = float(wilcoxon(diffs, zero_method="wilcox", alternative="two-sided").pvalue)
        except Exception:
            p = float("nan")
        comparisons.append({
            "a": a, "b": b, "mean_diff": float(diffs.mean()),
            "ci": bootstrap_ci(diffs), "wins": wins, "ties": ties, "losses": losses,
            "p_value": p, "median_diff": float(np.median(diffs)),
        })
    (RESULTS / "comparisons.json").write_text(json.dumps(comparisons, ensure_ascii=False, indent=2), encoding="utf-8")

    # volume-stratified analysis on positive test cases
    positive_ids = sorted([cid for cid in test_ids if meta[cid]["lesion_volume_ml"] > 0], key=lambda c: meta[c]["lesion_volume_ml"])
    vols = np.array([meta[c]["lesion_volume_ml"] for c in positive_ids])
    edges = np.quantile(vols, [0, 0.25, 0.5, 0.75, 1.0])
    bins = []
    for i in range(4):
        lo, hi = edges[i], edges[i+1]
        if i == 3:
            cids = [c for c in positive_ids if meta[c]["lesion_volume_ml"] >= lo]
        else:
            cids = [c for c in positive_ids if lo <= meta[c]["lesion_volume_ml"] < hi]
        entry = {"bin": i+1, "lo": float(lo), "hi": float(hi), "n": len(cids)}
        for m in MODELS:
            d = {r["case_id"]: r["dice"] for r in metrics[m]["per_case"]}
            entry[m] = float(np.mean([d[c] for c in cids])) if cids else float("nan")
        bins.append(entry)
    (RESULTS / "volume_bins.json").write_text(json.dumps(bins, ensure_ascii=False, indent=2), encoding="utf-8")

    # training time summary
    train_times = {}
    for m in MODELS:
        hist = load_json(PROJECT / "runs" / m / "history.json")
        train_times[m] = float(sum(r["time_sec"] for r in hist))
    (RESULTS / "training_times.json").write_text(json.dumps(train_times, indent=2), encoding="utf-8")
    print("comparisons:", json.dumps(comparisons, ensure_ascii=False, indent=2))
    print("volume bins:", json.dumps(bins, ensure_ascii=False, indent=2))
    print("train times:", train_times)

if __name__ == "__main__":
    main()
