from __future__ import annotations
import numpy as np


def counts_from_pred(pred: np.ndarray, target: np.ndarray):
    p = pred.astype(bool)
    t = target.astype(bool)
    tp = int(np.logical_and(p, t).sum())
    fp = int(np.logical_and(p, ~t).sum())
    fn = int(np.logical_and(~p, t).sum())
    tn = int(np.logical_and(~p, ~t).sum())
    return tp, fp, fn, tn


def metrics_from_counts(tp, fp, fn, tn):
    eps = 1e-12
    denom_dice = 2 * tp + fp + fn
    denom_iou = tp + fp + fn
    # convention for an empty ground truth and empty prediction
    dice = 1.0 if denom_dice == 0 else (2 * tp + eps) / (denom_dice + eps)
    iou = 1.0 if denom_iou == 0 else (tp + eps) / (denom_iou + eps)
    pa = (tp + tn) / max(tp + tn + fp + fn, 1)
    precision = 1.0 if (tp + fp) == 0 and (tp + fn) == 0 else ((tp / (tp + fp)) if (tp + fp) > 0 else 0.0)
    recall = 1.0 if (tp + fn) == 0 and (tp + fp) == 0 else ((tp / (tp + fn)) if (tp + fn) > 0 else 0.0)
    return {
        "dice": float(dice), "iou": float(iou), "pixel_acc": float(pa),
        "precision": float(precision), "recall": float(recall),
        "tp": int(tp), "fp": int(fp), "fn": int(fn), "tn": int(tn),
    }


def mean_std(rows, keys=("dice", "iou", "pixel_acc", "precision", "recall")):
    out = {}
    for k in keys:
        v = np.array([r[k] for r in rows], dtype=float)
        out[k] = {"mean": float(v.mean()), "std": float(v.std(ddof=1)) if len(v) > 1 else 0.0,
                  "median": float(np.median(v)), "min": float(v.min()), "max": float(v.max())}
    return out
