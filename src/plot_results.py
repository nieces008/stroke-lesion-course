from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
from matplotlib.colors import to_rgb
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from PIL import Image

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / "results"
FIG = RESULTS / "figures"
GAL = RESULTS / "gallery"
FIG.mkdir(exist_ok=True); GAL.mkdir(exist_ok=True)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial"]
plt.rcParams["axes.unicode_minus"] = False
NAVY="#0B1F33"; TEAL="#0E7C86"; ORANGE="#F2A541"; CORAL="#E45756"; GREEN="#2A9D8F"; MUTED="#6B7C93"; LIGHT="#F5F7FA"
COLORS={"MLP":CORAL,"CNN":ORANGE,"UNET":TEAL}
LABELS={"mlp":"MLP","cnn":"CNN","unet":"U-Net"}
PANEL_COLORS={"mlp":CORAL,"cnn":ORANGE,"unet":"#3B82F6"}
MODELS=["mlp","cnn","unet"]
PROCESSED = Path(r"D:\datasets\ISLES-2022\processed_128")


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def metrics():
    return {m: load_json(RESULTS / f"metrics_{m}.json") for m in MODELS}


def histories():
    return {m: load_json(PROJECT / "runs" / m / "history.json") for m in MODELS}


def training_curves():
    h = histories()
    mets = metrics()
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.25), facecolor="white")
    for m in MODELS:
        ep = [r["epoch"] for r in h[m]]
        axes[0].plot(ep, [r["train_loss"] for r in h[m]], color=COLORS[m.upper()], lw=2.1, label=LABELS[m])
        axes[1].plot(ep, [r["val_dice"] for r in h[m]], color=COLORS[m.upper()], lw=2.1, label=LABELS[m])
        best_row = max(h[m], key=lambda r: r["val_dice"])
        be = best_row["epoch"]; bd = best_row["val_dice"]
        axes[1].scatter([be], [bd], s=30, color=COLORS[m.upper()], zorder=5, edgecolors="white", linewidths=1.2)
    axes[0].set_xlabel("Epoch", color=NAVY); axes[0].set_ylabel("训练损失", color=NAVY)
    axes[0].set_title("训练损失（越低越好）", fontsize=12.5, color=NAVY, loc="left", weight="bold")
    axes[1].set_xlabel("Epoch", color=NAVY); axes[1].set_ylabel("验证集平均 Dice", color=NAVY)
    axes[1].set_title("验证集 Dice（按病例聚合，阈值 0.5）", fontsize=12.5, color=NAVY, loc="left", weight="bold")
    for ax in axes:
        ax.grid(alpha=0.22); ax.set_axisbelow(True)
        for s in ["top", "right"]: ax.spines[s].set_visible(False)
        ax.legend(frameon=False, fontsize=10)
    axes[1].set_ylim(0, 0.68)
    plt.tight_layout()
    fig.savefig(FIG/"fig_training_curves.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def metrics_bar():
    mets = metrics()
    keys = ["dice", "iou", "precision", "recall"]
    labels = ["Dice", "IoU", "Precision", "Recall"]
    x = np.arange(len(keys)); width = 0.25
    fig, ax = plt.subplots(figsize=(8.8, 4.5), facecolor="white")
    for i, m in enumerate(MODELS):
        means = [mets[m]["test"][k]["mean"] for k in keys]
        stds = [mets[m]["test"][k]["std"] for k in keys]
        bars = ax.bar(x + (i-1)*width, means, width, yerr=stds, capsize=3,
                      color=COLORS[m.upper()], alpha=0.9, label=LABELS[m],
                      error_kw={"ecolor": "#7F8FA0", "lw": 1.0})
        for b, v in zip(bars, means):
            ax.text(b.get_x()+b.get_width()/2, v+0.015, f"{v:.2f}", ha="center", va="bottom", fontsize=8.5, color=NAVY)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=11)
    ax.set_ylim(0, 1.0); ax.set_ylabel("测试集病例级均值", color=NAVY)
    ax.set_title("三种方法在测试集上的分割指标（误差棒为病例级标准差）", fontsize=12.5, color=NAVY, loc="left", weight="bold")
    ax.grid(axis="y", alpha=0.22); ax.set_axisbelow(True)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    ax.legend(frameon=False, ncol=3, loc="upper right", fontsize=10)
    plt.tight_layout()
    fig.savefig(FIG/"fig_metrics_bar.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def threshold_curves():
    mets = metrics()
    fig, ax = plt.subplots(figsize=(8.6, 4.4), facecolor="white")
    for m in MODELS:
        sw = mets[m]["val_sweep"]
        ts = [r["threshold"] for r in sw]; ds = [r["dice"] for r in sw]
        ax.plot(ts, ds, color=COLORS[m.upper()], lw=2.1, marker="o", ms=3.5, label=LABELS[m])
        t = mets[m]["threshold"]; d = mets[m]["val_best"]["dice"]
        ax.scatter([t], [d], s=70, color=COLORS[m.upper()], edgecolors="white", linewidths=1.4, zorder=5)
        ax.annotate(f"{t:.2f}", (t, d), textcoords="offset points", xytext=(5, 6), fontsize=8.5, color=COLORS[m.upper()], fontweight="bold")
    ax.set_xlabel("概率阈值", color=NAVY); ax.set_ylabel("验证集平均 Dice", color=NAVY)
    ax.set_title("验证集阈值搜索：选择每个模型的峰值阈值", fontsize=12.5, color=NAVY, loc="left", weight="bold")
    ax.grid(alpha=0.22); ax.set_axisbelow(True)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=10)
    plt.tight_layout()
    fig.savefig(FIG/"fig_thresholds.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def error_analysis():
    mets = metrics()
    bins = load_json(RESULTS / "volume_bins.json")
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.2), facecolor="white")
    ax = axes[0]
    x = np.arange(len(bins))
    for m in MODELS:
        ax.plot(x, [b[m] for b in bins], marker="o", lw=2.0, color=COLORS[m.upper()], label=LABELS[m])
    labels = []
    for b in bins:
        hi = b["hi"]
        labels.append(f"Q{b['bin']}\n≤{hi:.1f} mL" if b["bin"] < 4 else f"Q{b['bin']}\n>{b['lo']:.1f} mL")
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylim(0, 0.85); ax.set_ylabel("测试集平均 Dice", color=NAVY)
    ax.set_title("按病灶体积四分位分层", fontsize=12.5, color=NAVY, loc="left", weight="bold")
    ax.grid(alpha=0.22); ax.set_axisbelow(True)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    ax.legend(frameon=False, fontsize=9.5)
    ax = axes[1]
    data = [[r["dice"] for r in mets[m]["per_case"]] for m in MODELS]
    bp = ax.boxplot(data, tick_labels=[LABELS[m] for m in MODELS], patch_artist=True, widths=0.45, showfliers=False)
    for patch, m in zip(bp["boxes"], MODELS):
        patch.set_facecolor(COLORS[m.upper()]); patch.set_alpha(0.30)
    for med in bp["medians"]:
        med.set_color(NAVY); med.set_linewidth(2)
    rng = np.random.default_rng(3)
    for i, (m, vals) in enumerate(zip(MODELS, data), start=1):
        y = np.array(vals)
        ax.scatter(i + rng.uniform(-0.12, 0.12, len(y)), y, s=12, color=COLORS[m.upper()], alpha=0.55, edgecolors="none", zorder=3)
    ax.set_ylim(0, 1.0); ax.set_ylabel("病例级 Dice", color=NAVY)
    ax.set_title("测试集病例级 Dice 分布", fontsize=12.5, color=NAVY, loc="left", weight="bold")
    ax.grid(axis="y", alpha=0.22); ax.set_axisbelow(True)
    for s in ["top", "right"]: ax.spines[s].set_visible(False)
    plt.tight_layout()
    fig.savefig(FIG/"fig_error_analysis.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def efficiency():
    mets = metrics()
    times = load_json(RESULTS / "training_times.json")
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.0), facecolor="white")
    for ax, key, xlabel in [(axes[0], "params", "参数量（M）"), (axes[1], "time", "训练时间（分钟）")]:
        for m in MODELS:
            x = mets[m]["params"] / 1e6 if key == "params" else times[m] / 60.0
            y = mets[m]["test"]["dice"]["mean"]
            ax.scatter([x], [y], s=130, color=COLORS[m.upper()], edgecolors="white", linewidths=1.5, zorder=4)
            ax.annotate(LABELS[m], (x, y), textcoords="offset points", xytext=(0, 12), ha="center", fontsize=10, color=NAVY, fontweight="bold")
        ax.set_xlabel(xlabel, color=NAVY); ax.set_ylabel("测试集 Dice", color=NAVY)
        ax.grid(alpha=0.22); ax.set_axisbelow(True)
        for s in ["top", "right"]: ax.spines[s].set_visible(False)
    axes[0].set_title("参数量 vs 精度", fontsize=12.5, color=NAVY, loc="left", weight="bold")
    axes[1].set_title("训练时间 vs 精度", fontsize=12.5, color=NAVY, loc="left", weight="bold")
    axes[0].set_xlim(0, 33); axes[0].set_ylim(0, 0.7)
    axes[1].set_xlim(0, max(times[m] for m in MODELS)/60*1.2); axes[1].set_ylim(0, 0.7)
    plt.tight_layout()
    fig.savefig(FIG/"fig_efficiency.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _load_case(cid):
    d = np.load(PROCESSED / f"{cid}.npz")
    return d["images"], d["mask"]


def _choose_slice(mask):
    areas = mask.reshape(mask.shape[0], -1).sum(axis=1)
    return int(np.argmax(areas)) if areas.max() > 0 else 0


def _panel(ax, img, mask=None, pred=None, color=CORAL, title=""):
    ax.imshow(img, cmap="gray", vmin=0, vmax=255)
    if mask is not None and (mask > 0).any():
        ov = np.zeros((*mask.shape, 4), dtype=float)
        ov[mask > 0] = [0.16, 0.62, 0.56, 0.30]
        ax.imshow(ov)
        ax.contour(mask, levels=[0.5], colors=[GREEN], linewidths=1.0)
    if pred is not None and pred.any():
        ov = np.zeros((*pred.shape, 4), dtype=float)
        c = to_rgb(color)
        ov[pred] = [c[0], c[1], c[2], 0.42]
        ax.imshow(ov)
    ax.set_title(title, fontsize=10.5, color=NAVY, pad=5)
    ax.axis("off")


def qualitative():
    mets = metrics()
    summary = load_json(PROJECT / "data" / "dataset_summary.json")
    split = load_json(PROJECT / "data" / "splits.json")
    meta = {c["case_id"]: c for c in summary["cases"]}
    pos = sorted([cid for cid in split["test"] if meta[cid]["lesion_volume_ml"] > 0], key=lambda c: meta[c]["lesion_volume_ml"])
    picks = [pos[max(0, int(0.15*(len(pos)-1)))], pos[len(pos)//2], pos[-1]]
    probs = {m: np.load(RESULTS / f"test_probs_{m}.npz") for m in MODELS}
    fig, axes = plt.subplots(3, 5, figsize=(15.2, 9.6), facecolor="white")
    for row, cid in enumerate(picks):
        images, mask = _load_case(cid); k = _choose_slice(mask)
        img = images[k, 0]; gt = mask[k]
        vol = meta[cid]["lesion_volume_ml"]
        _panel(axes[row,0], img, title="FLAIR")
        _panel(axes[row,1], img, mask=gt, title="专家标注")
        for col, m in enumerate(MODELS, start=2):
            prob = probs[m][cid][k].astype(np.float32) / 255.0
            pred = prob >= mets[m]["threshold"]
            mrow = next(r for r in mets[m]["per_case"] if r["case_id"] == cid)
            _panel(axes[row,col], img, mask=gt, pred=pred, color=PANEL_COLORS[m],
                   title=f"{LABELS[m]} · Dice {mrow['dice']:.3f}")
        axes[row,0].text(-0.15, 0.5, f"病例 {cid.replace('sub-strokecase','#')}\n{vol:.1f} mL", transform=axes[row,0].transAxes,
                         rotation=90, va="center", ha="right", fontsize=10.5, color=NAVY, fontweight="bold")
    fig.suptitle("测试集定性对比：绿色轮廓为专家标注，彩色填充为模型预测", fontsize=14, color=NAVY, y=1.01)
    plt.tight_layout()
    fig.savefig(FIG/"fig_qualitative.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def gallery():
    mets = metrics()
    summary = load_json(PROJECT / "data" / "dataset_summary.json")
    split = load_json(PROJECT / "data" / "splits.json")
    meta = {c["case_id"]: c for c in summary["cases"]}
    pos = sorted([cid for cid in split["test"] if meta[cid]["lesion_volume_ml"] > 0], key=lambda c: meta[c]["lesion_volume_ml"])
    idx = np.linspace(0, len(pos)-1, 12).round().astype(int)
    picks = []
    for i in idx:
        if pos[i] not in picks:
            picks.append(pos[i])
    probs = {m: np.load(RESULTS / f"test_probs_{m}.npz") for m in MODELS}
    items = []
    for cid in picks:
        images, mask = _load_case(cid); k = _choose_slice(mask)
        img = images[k, 0]; gt = mask[k]
        vol = meta[cid]["lesion_volume_ml"]
        size = "small" if vol < 5 else ("medium" if vol <= 20 else "large")
        size_label = {"small":"小病灶","medium":"中等病灶","large":"大病灶"}[size]
        fig, axes = plt.subplots(1, 5, figsize=(12.4, 2.75), facecolor="white")
        _panel(axes[0], img, title="FLAIR")
        _panel(axes[1], img, mask=gt, title="专家标注")
        for col, m in enumerate(MODELS, start=2):
            prob = probs[m][cid][k].astype(np.float32) / 255.0
            pred = prob >= mets[m]["threshold"]
            _panel(axes[col], img, mask=gt, pred=pred, color=PANEL_COLORS[m], title=LABELS[m])
        fig.suptitle(f"病例 {cid.replace('sub-strokecase','#')} · {vol:.1f} mL", fontsize=11.5, color=NAVY, y=1.03)
        plt.tight_layout()
        out = GAL / f"{cid}.png"
        fig.savefig(out, dpi=170, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        item = {"case_id": cid, "label": "病例 " + cid.replace("sub-strokecase","#"), "file": f"{cid}.png",
                "image": f"/gallery-img/{cid}.png", "volume": round(float(vol),1), "size": size, "size_label": size_label}
        for m in MODELS:
            row = next(r for r in mets[m]["per_case"] if r["case_id"] == cid)
            item[f"{m}_dice"] = round(float(row["dice"]), 3)
        items.append(item)
    (RESULTS / "gallery.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    training_curves(); metrics_bar(); threshold_curves(); error_analysis(); efficiency(); qualitative(); gallery()
    print("saved result figures and gallery")
