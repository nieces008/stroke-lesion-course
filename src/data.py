from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import torch
from torch.utils.data import Dataset, WeightedRandomSampler

PROJECT = Path(__file__).resolve().parents[1]
SUMMARY_PATH = PROJECT / "data" / "dataset_summary.json"
SPLIT_PATH = PROJECT / "data" / "splits.json"
PROCESSED_DIR = Path(r"D:\datasets\ISLES-2022\processed_128")


def load_summary():
    if not SUMMARY_PATH.exists():
        raise FileNotFoundError(f"Missing {SUMMARY_PATH}; run preprocess.py first")
    return json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))


def load_split():
    return json.loads(SPLIT_PATH.read_text(encoding="utf-8"))


class SliceDataset(Dataset):
    """Dataset of axial slices. All cases are small (~0.6 GB total), so preload to RAM."""
    def __init__(self, case_ids, summary=None, preload=True, augment=False):
        self.summary = summary or load_summary()
        self.meta = {c["case_id"]: c for c in self.summary["cases"]}
        self.case_ids = list(case_ids)
        self.augment = augment
        self.records = []
        self.cases = {}
        for cid in self.case_ids:
            meta = self.meta[cid]
            if preload:
                d = np.load(PROCESSED_DIR / f"{cid}.npz")
                self.cases[cid] = (d["images"], d["mask"], d["orig_shape"])
            pos = set(meta["positive_slice_indices"])
            for k in range(meta["total_slices"]):
                w = 5.0 if k in pos else (1.0 if meta["brain_frac"][k] > 0.02 else 0.2)
                self.records.append((cid, k, w, k in pos))

    def __len__(self):
        return len(self.records)

    def __getitem__(self, idx):
        cid, k, _, _ = self.records[idx]
        if cid in self.cases:
            imgs, mask, _ = self.cases[cid]
        else:
            d = np.load(PROCESSED_DIR / f"{cid}.npz")
            imgs, mask = d["images"], d["mask"]
        x = imgs[k].astype(np.float32) / 255.0
        y = mask[k].astype(np.float32)[None, ...]
        return torch.from_numpy(x), torch.from_numpy(y), cid, k

    def sampler(self):
        weights = [r[2] for r in self.records]
        return WeightedRandomSampler(weights, num_samples=len(weights), replacement=True)


def load_case(cid, summary=None):
    d = np.load(PROCESSED_DIR / f"{cid}.npz")
    return d["images"], d["mask"], d["orig_shape"]
