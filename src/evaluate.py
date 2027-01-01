from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np
import torch

from data import SliceDataset, load_summary, load_split
from metrics import counts_from_pred, metrics_from_counts, mean_std
from models import build_model
from train import predict_probs

PROJECT = Path(__file__).resolve().parents[1]
RUNS = PROJECT / "runs"
RESULTS = PROJECT / "results"
RESULTS.mkdir(exist_ok=True)


def metrics_for_case(prob, mask, threshold):
    pred = prob >= threshold
    tp = fp = fn = tn = 0
    for k in range(prob.shape[0]):
        a, b, c, d = counts_from_pred(pred[k], mask[k])
        tp += a; fp += b; fn += c; tn += d
    return metrics_from_counts(tp, fp, fn, tn)


def bootstrap_ci(values, n_boot=10000, seed=42):
    rng = np.random.default_rng(seed)
    v = np.asarray(values, dtype=float)
    n = len(v)
    means = np.array([v[rng.integers(0, n, n)].mean() for _ in range(n_boot)])
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def evaluate_checkpoint(name, ckpt_name, ds, mask_ds, val_ids, test_ids, device, batch_size=32):
    ckpt = torch.load(RUNS / name / f"{ckpt_name}.pt", map_location=device, weights_only=True)
    model = build_model(name).to(device)
    model.load_state_dict(ckpt["state_dict"])
    model.eval()
    print("loaded", name, ckpt_name, "best epoch", ckpt["epoch"], "params", ckpt["params"])

    val_probs = {}
    for cid in val_ids:
        images, _, _ = ds.cases[cid]
        val_probs[cid] = predict_probs(model, images, device, batch_size).astype(np.float32)

    thresholds = [round(float(t), 2) for t in np.arange(0.10, 0.91, 0.05)]
    sweep = []
    for t in thresholds:
        rows = [metrics_for_case(val_probs[cid], mask_ds.cases[cid][1], t) for cid in val_ids]
        vm = mean_std(rows)
        sweep.append({"threshold": t, "dice": vm["dice"]["mean"], "iou": vm["iou"]["mean"],
                      "precision": vm["precision"]["mean"], "recall": vm["recall"]["mean"],
                      "pixel_acc": vm["pixel_acc"]["mean"]})
    best = max(sweep, key=lambda r: (r["dice"], -abs(r["threshold"] - 0.5)))
    best_t = best["threshold"]
    print(name, ckpt_name, "best threshold", best_t, "val dice", round(best["dice"], 4))

    test_rows = []
    test_probs = {}
    for cid in test_ids:
        images, mask, _ = ds.cases[cid]
        prob = predict_probs(model, images, device, batch_size)
        test_probs[cid] = (np.clip(prob, 0, 1) * 255).round().astype(np.uint8)
        m = metrics_for_case(prob, mask, best_t)
        m["case_id"] = cid
        test_rows.append(m)
    at_half = [metrics_for_case(test_probs[cid].astype(np.float32) / 255.0, mask_ds.cases[cid][1], 0.5) for cid in test_ids]
    test_summary = mean_std(test_rows)
    test_half = mean_std(at_half)
    micro_tp = sum(r["tp"] for r in test_rows); micro_fp = sum(r["fp"] for r in test_rows)
    micro_fn = sum(r["fn"] for r in test_rows); micro_tn = sum(r["tn"] for r in test_rows)
    micro = metrics_from_counts(micro_tp, micro_fp, micro_fn, micro_tn)
    out = {
        "model": name, "checkpoint": ckpt_name, "params": int(ckpt["params"]),
        "best_epoch": int(ckpt["epoch"]), "threshold": float(best_t),
        "val_sweep": sweep, "val_best": best,
        "test": test_summary, "test_micro": micro, "test_at_0.5": test_half,
        "test_dice_ci95": bootstrap_ci([r["dice"] for r in test_rows]),
        "per_case": test_rows,
    }
    return out, test_probs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["mlp", "cnn", "unet"])
    ap.add_argument("--batch", type=int, default=32)
    args = ap.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("device", device)
    summary = load_summary()
    split = load_split()
    val_ids, test_ids = split["val"], split["test"]
    ds = SliceDataset(val_ids + test_ids, summary, preload=True)
    for name in args.models:
        cands = []
        for ckpt_name in ["best", "last"]:
            p = RUNS / name / f"{ckpt_name}.pt"
            if not p.exists():
                continue
            out, probs = evaluate_checkpoint(name, ckpt_name, ds, ds, val_ids, test_ids, device, args.batch)
            cands.append((out, probs))
        best_out, best_probs = max(cands, key=lambda x: x[0]["val_best"]["dice"])
        (RESULTS / f"metrics_{name}.json").write_text(json.dumps(best_out, ensure_ascii=False, indent=2), encoding="utf-8")
        np.savez_compressed(RESULTS / f"test_probs_{name}.npz", **{cid: best_probs[cid] for cid in test_ids})
        print("CHOSEN", name, best_out["checkpoint"], "val dice", round(best_out["val_best"]["dice"], 4),
              "TEST dice", round(best_out["test"]["dice"]["mean"], 4),
              "micro dice", round(best_out["test_micro"]["dice"], 4))

if __name__ == "__main__":
    main()
