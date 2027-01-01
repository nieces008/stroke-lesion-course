from __future__ import annotations
import argparse, json, math, random, time
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader

from data import SliceDataset, load_summary, load_split
from metrics import counts_from_pred, metrics_from_counts, mean_std
from models import build_model, count_parameters

PROJECT = Path(__file__).resolve().parents[1]
RUNS = PROJECT / "runs"


def seed_everything(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def dice_loss_logits(logits, target, eps=1e-6):
    prob = torch.sigmoid(logits)
    inter = (prob * target).sum(dim=(1, 2, 3))
    denom = prob.sum(dim=(1, 2, 3)) + target.sum(dim=(1, 2, 3))
    dice = (2 * inter + eps) / (denom + eps)
    return 1.0 - dice.mean()


def augment_batch(x, y):
    """Same geometric augmentation for image and mask; photometric scaling only on foreground."""
    b = x.size(0)
    dev = x.device
    flip = torch.rand(b, device=dev) < 0.5
    if flip.any():
        fm = flip[:, None, None, None]
        x = torch.where(fm, x.flip(-1), x)
        y = torch.where(fm, y.flip(-1), y)
    angle = (torch.rand(b, device=dev) * 2 - 1) * math.radians(10)
    scale = 1.0 + (torch.rand(b, device=dev) * 2 - 1) * 0.10
    tx = (torch.rand(b, device=dev) * 2 - 1) * 0.05
    ty = (torch.rand(b, device=dev) * 2 - 1) * 0.05
    cos = torch.cos(angle) / scale
    sin = torch.sin(angle) / scale
    theta = torch.stack([
        torch.stack([cos, -sin, tx], dim=1),
        torch.stack([sin, cos, ty], dim=1),
    ], dim=1)
    grid = F.affine_grid(theta, x.size(), align_corners=False)
    x = F.grid_sample(x, grid, mode="bilinear", padding_mode="zeros", align_corners=False)
    y = F.grid_sample(y, grid, mode="nearest", padding_mode="zeros", align_corners=False)
    factor = 1.0 + (torch.rand(b, device=dev) * 2 - 1) * 0.10
    brain = (x.sum(dim=1, keepdim=True) > 0).float()
    x = torch.where(brain > 0, (x * factor[:, None, None, None]).clamp(0, 1), x)
    return x, y


@torch.no_grad()
def predict_probs(model, images, device, batch_size=32, use_amp=True):
    model.eval()
    out = []
    for i in range(0, len(images), batch_size):
        arr = images[i:i + batch_size].astype(np.float32) / 255.0
        x = torch.from_numpy(arr).to(device, non_blocking=True)
        with torch.amp.autocast("cuda", dtype=torch.float16, enabled=use_amp and device.type == "cuda"):
            logits = model(x)
        out.append(torch.sigmoid(logits.float()).cpu().numpy()[:, 0])
    return np.concatenate(out, axis=0)


def evaluate_cases(model, case_ids, ds, device, threshold=0.5, batch_size=32):
    rows = []
    for cid in case_ids:
        images, mask, _ = ds.cases[cid]
        prob = predict_probs(model, images, device, batch_size)
        pred = prob >= threshold
        tp = fp = fn = tn = 0
        for k in range(len(images)):
            a, b, c, d = counts_from_pred(pred[k], mask[k])
            tp += a; fp += b; fn += c; tn += d
        m = metrics_from_counts(tp, fp, fn, tn)
        m["case_id"] = cid
        rows.append(m)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["mlp", "cnn", "unet"], required=True)
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--pos_weight", type=float, default=5.0)
    ap.add_argument("--amp", action="store_true", default=True)
    args = ap.parse_args()

    seed_everything(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("device:", device, torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
    summary = load_summary()
    split = load_split()
    train_ids, val_ids = split["train"], split["val"]
    print(f"train={len(train_ids)} val={len(val_ids)} test={len(split['test'])}")

    train_ds = SliceDataset(train_ids, summary)
    val_ds = SliceDataset(val_ids, summary)
    print("train slices", len(train_ds), "val slices", len(val_ds))

    train_loader = DataLoader(train_ds, batch_size=args.batch, sampler=train_ds.sampler(),
                              num_workers=0, pin_memory=True, drop_last=False)
    model = build_model(args.model).to(device)
    n_params = count_parameters(model)
    print("params:", n_params)

    criterion = nn.BCEWithLogitsLoss(pos_weight=torch.tensor([args.pos_weight], device=device))
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    scaler = torch.amp.GradScaler("cuda", enabled=args.amp and device.type == "cuda")

    run_dir = RUNS / args.model
    run_dir.mkdir(parents=True, exist_ok=True)
    history = []
    best_dice = -1.0
    t0 = time.time()

    for epoch in range(1, args.epochs + 1):
        model.train()
        losses = []
        t_ep = time.time()
        for x, y, _, _ in train_loader:
            x = x.to(device, non_blocking=True)
            y = y.to(device, non_blocking=True)
            if epoch >= 1:
                x, y = augment_batch(x, y)
            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", dtype=torch.float16, enabled=args.amp and device.type == "cuda"):
                logits = model(x)
                bce = criterion(logits, y)
                dl = dice_loss_logits(logits, y)
                loss = 0.5 * bce + 0.5 * dl
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
            scaler.step(optimizer)
            scaler.update()
            losses.append(float(loss.detach().cpu()))
        scheduler.step()

        val_rows = evaluate_cases(model, val_ids, val_ds, device, threshold=0.5, batch_size=args.batch)
        vm = mean_std(val_rows)
        val_dice = vm["dice"]["mean"]
        rec = {
            "epoch": epoch, "train_loss": float(np.mean(losses)),
            "val_dice": val_dice, "val_iou": vm["iou"]["mean"],
            "val_pixel_acc": vm["pixel_acc"]["mean"], "val_precision": vm["precision"]["mean"],
            "val_recall": vm["recall"]["mean"], "lr": float(scheduler.get_last_lr()[0]),
            "time_sec": float(time.time() - t_ep),
        }
        history.append(rec)
        flag = ""
        if val_dice > best_dice:
            best_dice = val_dice
            torch.save({"model": args.model, "state_dict": model.state_dict(),
                        "epoch": epoch, "val_dice": val_dice, "params": n_params,
                        "config": vars(args)}, run_dir / "best.pt")
            flag = " *best"
        print(f"epoch {epoch:02d}/{args.epochs} train_loss={rec['train_loss']:.4f} "
              f"val_dice={val_dice:.4f} val_iou={rec['val_iou']:.4f} "
              f"val_recall={rec['val_recall']:.4f} time={rec['time_sec']:.1f}s{flag}", flush=True)
        (run_dir / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")

    torch.save({"model": args.model, "state_dict": model.state_dict(), "epoch": args.epochs,
                "params": n_params, "config": vars(args)}, run_dir / "last.pt")
    print("done, best val dice", best_dice, "total time", round(time.time() - t0, 1))

if __name__ == "__main__":
    main()
