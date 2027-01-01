from __future__ import annotations
import json, sys, time
from pathlib import Path
import numpy as np
import nibabel as nib
from nibabel.processing import resample_from_to
from PIL import Image

ROOT = Path(r"D:\datasets\ISLES-2022")
OUT = Path(r"D:\datasets\ISLES-2022\processed_128")
SIZE = 128
MODALITIES = [("FLAIR", "anat", "FLAIR"), ("DWI", "dwi", "dwi"), ("ADC", "dwi", "adc")]


def find_case_files():
    cases = {}
    for subset in ["ISLES-2022-1", "ISLES-2022-2"]:
        base = ROOT / subset
        for case_dir in sorted(base.glob("sub-strokecase*")):
            if not case_dir.is_dir():
                continue
            cid = case_dir.name
            ses = case_dir / "ses-0001"
            entry = cases.setdefault(cid, {})
            for mod, folder, suffix in MODALITIES:
                fs = list((ses / folder).glob(f"*_{suffix}.nii.gz"))
                if fs:
                    entry[mod] = fs[0]
            msk = list((ROOT / "ISLES-2022-1" / "derivatives" / cid / "ses-0001").glob("*_msk.nii.gz"))
            if msk:
                entry["MSK"] = msk[0]
    return cases


def load_canonical(path, ref_img=None, order=1):
    img = nib.as_closest_canonical(nib.load(str(path)))
    if ref_img is not None:
        same_shape = img.shape == ref_img.shape
        same_affine = np.allclose(img.affine, ref_img.affine, atol=1e-4)
        if not (same_shape and same_affine):
            img = resample_from_to(img, (ref_img.shape, ref_img.affine), order=order)
    return img


def robust_norm(vol: np.ndarray) -> np.ndarray:
    vol = vol.astype(np.float32, copy=False)
    fg = vol > 0
    vals = vol[fg]
    if vals.size < 50:
        return np.zeros_like(vol, dtype=np.float32)
    p1, p99 = np.percentile(vals, [1, 99])
    if p99 <= p1 + 1e-6:
        return np.zeros_like(vol, dtype=np.float32)
    out = np.clip(vol, p1, p99)
    out = (out - p1) / (p99 - p1)
    out[~fg] = 0.0
    return out.astype(np.float32)


def resize_slice(arr: np.ndarray, nearest: bool = False) -> np.ndarray:
    if nearest:
        im = Image.fromarray((arr > 0).astype(np.uint8) * 255, mode="L")
        im = im.resize((SIZE, SIZE), Image.NEAREST)
        return (np.asarray(im) > 127).astype(np.uint8)
    im = Image.fromarray(arr.astype(np.float32), mode="F").resize((SIZE, SIZE), Image.BILINEAR)
    return np.clip(np.asarray(im, dtype=np.float32), 0.0, 1.0)


def process_case(cid: str, entry: dict) -> dict:
    # All modalities are resampled to the expert mask grid (native DWI space).
    # This avoids up-sampling the 2 mm DWI/ADC to the high-resolution FLAIR grid.
    ref = load_canonical(entry["MSK"])
    ref_shape = ref.shape
    affine = ref.affine
    zooms = np.sqrt((affine[:3, :3] ** 2).sum(axis=0)).astype(float)
    voxel_vol_mm3 = abs(float(np.linalg.det(affine[:3, :3])))
    data = {}
    for mod in ["FLAIR", "DWI", "ADC"]:
        img = load_canonical(entry[mod], ref_img=ref, order=1)
        data[mod] = np.asarray(img.get_fdata(dtype=np.float32))
    msk = (np.asarray(ref.get_fdata(dtype=np.float32)) > 0.5).astype(np.uint8)
    # 3D lesion volume in mL (native/canonical voxel grid)
    lesion_voxels = int(msk.sum())
    lesion_ml = lesion_voxels * voxel_vol_mm3 / 1000.0

    x, y, z = ref_shape
    # images normalized before resize, then converted to 8-bit storage
    norm = {mod: robust_norm(data[mod]) for mod in ["FLAIR", "DWI", "ADC"]}
    brain = (data["FLAIR"] > 0) | (data["DWI"] > 0) | (data["ADC"] > 0)
    imgs = np.zeros((z, 3, SIZE, SIZE), dtype=np.uint8)
    masks = np.zeros((z, SIZE, SIZE), dtype=np.uint8)
    brain_frac = []
    pos_idx = []
    for k in range(z):
        sl = np.stack([norm["FLAIR"][:, :, k], norm["DWI"][:, :, k], norm["ADC"][:, :, k]], axis=0)
        for c in range(3):
            imgs[k, c] = (resize_slice(sl[c], nearest=False) * 255).round().astype(np.uint8)
        masks[k] = resize_slice(msk[:, :, k], nearest=True)
        brain_frac.append(float(brain[:, :, k].mean()))
        if masks[k].sum() > 0:
            pos_idx.append(k)
    out = {
        "case_id": cid,
        "lesion_voxels": lesion_voxels,
        "lesion_volume_ml": round(float(lesion_ml), 4),
        "orig_shape": [int(x), int(y), int(z)],
        "zooms": [round(float(v), 4) for v in zooms],
        "total_slices": int(z),
        "positive_slices": int(len(pos_idx)),
        "positive_slice_indices": pos_idx,
        "brain_frac": [round(float(v), 4) for v in brain_frac],
    }
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT / f"{cid}.npz", images=imgs, mask=masks, orig_shape=np.array([x, y, z], dtype=np.int32))
    return out


def main():
    t0 = time.time()
    cases = find_case_files()
    cids = sorted(cases)
    print("cases found:", len(cids))
    missing = [c for c in cids if not all(k in cases[c] for k in ["FLAIR", "DWI", "ADC", "MSK"])]
    if missing:
        print("MISSING:", missing[:10])
        sys.exit(1)
    summary = {"size": SIZE, "modalities": ["FLAIR", "DWI", "ADC"], "cases": []}
    for i, cid in enumerate(cids, 1):
        rec = process_case(cid, cases[cid])
        summary["cases"].append(rec)
        if i % 10 == 0 or i == len(cids):
            print(f"[{i}/{len(cids)}] {cid} vol={rec['lesion_volume_ml']:.3f}mL slices={rec['total_slices']} pos={rec['positive_slices']} elapsed={time.time()-t0:.1f}s", flush=True)
    vols = np.array([c["lesion_volume_ml"] for c in summary["cases"]])
    summary["stats"] = {
        "n_cases": len(cids),
        "total_slices": int(sum(c["total_slices"] for c in summary["cases"])),
        "positive_slices": int(sum(c["positive_slices"] for c in summary["cases"])),
        "lesion_volume_ml": {
            "mean": float(vols.mean()), "std": float(vols.std(ddof=0)),
            "median": float(np.median(vols)), "min": float(vols.min()),
            "q1": float(np.percentile(vols, 25)), "q3": float(np.percentile(vols, 75)),
            "max": float(vols.max()),
        },
        "empty_lesion_cases": int((vols == 0).sum()),
    }
    (OUT.parent / "dataset_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("DONE", summary["stats"], "elapsed", time.time()-t0)

if __name__ == "__main__":
    main()
