from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from sklearn.model_selection import train_test_split

PROJECT = Path(__file__).resolve().parents[1]
DATA = PROJECT / "data"
SRC = Path(r"D:\datasets\ISLES-2022\dataset_summary.json")
DATA.mkdir(exist_ok=True)
summary = json.loads(SRC.read_text(encoding="utf-8"))
(DATA / "dataset_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

cases = summary["cases"]
ids = np.array([c["case_id"] for c in cases])
vols = np.array([c["lesion_volume_ml"] for c in cases], dtype=float)
# Four volume strata: empty/low, medium, high, very high. Quantile edges on all cases.
q = np.quantile(vols, [0.0, 0.25, 0.5, 0.75, 1.0])
bins = np.searchsorted(q[1:-1], vols, side="right")
print("strata counts:", np.bincount(bins), "edges:", q)

idx = np.arange(len(ids))
tv_idx, test_idx = train_test_split(idx, test_size=38, random_state=42, stratify=bins)
tr_idx, val_idx = train_test_split(tv_idx, test_size=37, random_state=42, stratify=bins[tv_idx])

def pack(ix):
    return sorted([ids[i] for i in ix])

split = {
    "seed": 42,
    "split_policy": "patient-level, stratified by lesion-volume quartile",
    "counts": {"train": len(tr_idx), "val": len(val_idx), "test": len(test_idx)},
    "ratios": {"train": round(len(tr_idx)/len(ids), 4), "val": round(len(val_idx)/len(ids), 4), "test": round(len(test_idx)/len(ids), 4)},
    "train": pack(tr_idx), "val": pack(val_idx), "test": pack(test_idx),
    "volume_summary": {},
}
for name, ix in [("train", tr_idx), ("val", val_idx), ("test", test_idx)]:
    v = vols[ix]
    split["volume_summary"][name] = {
        "n": int(len(ix)), "positive_cases": int((v > 0).sum()), "empty_cases": int((v == 0).sum()),
        "mean": float(v.mean()), "median": float(np.median(v)), "max": float(v.max()),
        "lesion_slices": int(sum(cases[i]["positive_slices"] for i in ix)),
        "total_slices": int(sum(cases[i]["total_slices"] for i in ix)),
    }
(DATA / "splits.json").write_text(json.dumps(split, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps({k: split[k] for k in ["counts", "ratios", "volume_summary"]}, ensure_ascii=False, indent=2))
