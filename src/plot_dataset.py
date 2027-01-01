from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import matplotlib.font_manager as fm

PROJECT = Path(__file__).resolve().parents[1]
FIG = PROJECT / "results" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial"]
plt.rcParams["axes.unicode_minus"] = False

NAVY="#0B1F33"; TEAL="#0E7C86"; ORANGE="#F2A541"; CORAL="#E45756"; GREEN="#2A9D8F"; MUTED="#6B7C93"; LIGHT="#F5F7FA"
COLORS={"MLP":CORAL, "CNN":ORANGE, "UNet":TEAL}


def load_case(cid):
    d=np.load(Path(r"D:\datasets\ISLES-2022\processed_128")/f"{cid}.npz")
    return d["images"], d["mask"]


def modality_example():
    cid="sub-strokecase0001"
    imgs, mask = load_case(cid)
    areas = mask.reshape(mask.shape[0], -1).sum(axis=1)
    k = int(np.argmax(areas))
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.6), facecolor="white")
    titles=["FLAIR", "DWI", "ADC", "专家标注"]
    for i, ax in enumerate(axes):
        if i < 3:
            ax.imshow(imgs[k, i], cmap="gray", vmin=0, vmax=255)
            ax.set_title(titles[i], fontsize=13, color=NAVY, pad=8)
        else:
            ax.imshow(imgs[k, 0], cmap="gray", vmin=0, vmax=255)
            m = mask[k] > 0
            overlay = np.zeros((*m.shape, 4), dtype=float)
            overlay[m] = [0.94, 0.27, 0.27, 0.55]
            ax.imshow(overlay)
            ax.contour(m, levels=[0.5], colors=[CORAL], linewidths=1.2)
            ax.set_title("专家标注叠加", fontsize=13, color=NAVY, pad=8)
        ax.axis("off")
    fig.suptitle("ISLES-2022 多模态 MRI 与病灶标注（病例 0001，代表性轴位层面）", fontsize=15, color=NAVY, y=1.02)
    plt.tight_layout()
    fig.savefig(FIG/"fig_modalities.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def stats_plot():
    summary=json.loads((PROJECT/"data"/"dataset_summary.json").read_text(encoding="utf-8"))
    split=json.loads((PROJECT/"data"/"splits.json").read_text(encoding="utf-8"))
    vols=np.array([c["lesion_volume_ml"] for c in summary["cases"]])
    fig, axes=plt.subplots(1, 2, figsize=(12.5, 4.2), facecolor="white")
    ax=axes[0]
    x=np.log10(vols+0.1)
    ax.hist(x, bins=30, color=TEAL, alpha=0.85, edgecolor="white")
    ticks=[-1,0,1,2]
    ax.set_xticks(ticks); ax.set_xticklabels(["0", "1", "10", "100"])
    ax.set_xlabel("病灶体积（mL，对数刻度）", color=NAVY)
    ax.set_ylabel("病例数", color=NAVY)
    ax.set_title("病灶体积分布（n=250）", fontsize=13, color=NAVY, loc="left", weight="bold")
    ax.axvline(np.log10(np.median(vols)+0.1), color=CORAL, ls="--", lw=1.5)
    ax.text(np.log10(np.median(vols)+0.1)+0.05, ax.get_ylim()[1]*0.88, f"中位数 {np.median(vols):.1f} mL", color=CORAL, fontsize=9)
    ax.grid(axis="y", alpha=0.2)
    for s in ["top","right"]: ax.spines[s].set_visible(False)

    ax=axes[1]
    names=["train","val","test"]; labels=["训练集","验证集","测试集"]; cols=[TEAL, ORANGE, CORAL]
    counts=[split["counts"][n] for n in names]
    bars=ax.bar(labels, counts, color=cols, width=0.55)
    for b,c in zip(bars,counts):
        ax.text(b.get_x()+b.get_width()/2, b.get_height()+2, str(c), ha="center", fontsize=12, color=NAVY, weight="bold")
    ax.set_ylim(0, max(counts)*1.18)
    ax.set_ylabel("病例数", color=NAVY)
    ax.set_title("患者级数据划分（7.0 : 1.5 : 1.5）", fontsize=13, color=NAVY, loc="left", weight="bold")
    ax.grid(axis="y", alpha=0.2)
    for s in ["top","right"]: ax.spines[s].set_visible(False)
    plt.tight_layout()
    fig.savefig(FIG/"fig_dataset_stats.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def split_volume_plot():
    summary=json.loads((PROJECT/"data"/"dataset_summary.json").read_text(encoding="utf-8"))
    split=json.loads((PROJECT/"data"/"splits.json").read_text(encoding="utf-8"))
    meta={c["case_id"]:c for c in summary["cases"]}
    fig, ax=plt.subplots(figsize=(8.6,4.4), facecolor="white")
    data=[[meta[c]["lesion_volume_ml"] for c in split[k]] for k in ["train","val","test"]]
    bp=ax.boxplot(data, tick_labels=["训练集","验证集","测试集"], patch_artist=True, showfliers=False, widths=0.45)
    for patch, color in zip(bp["boxes"], [TEAL,ORANGE,CORAL]):
        patch.set_facecolor(color); patch.set_alpha(0.35)
    for med in bp["medians"]:
        med.set_color(NAVY); med.set_linewidth(2)
    # overlay points jittered
    rng=np.random.default_rng(0)
    for i, vals in enumerate(data, start=1):
        y=np.array(vals)
        xpos=i+rng.uniform(-0.12,0.12,size=len(y))
        ax.scatter(xpos, y, s=12, color=[TEAL,ORANGE,CORAL][i-1], alpha=0.55, edgecolors="none", zorder=3)
    ax.set_yscale("symlog", linthresh=0.5)
    ax.set_ylabel("病灶体积（mL，symlog）", color=NAVY)
    ax.set_title("三个子集的病灶体积分布（按体积四分位分层）", fontsize=13, color=NAVY, loc="left", weight="bold")
    ax.grid(axis="y", alpha=0.2)
    for s in ["top","right"]: ax.spines[s].set_visible(False)
    plt.tight_layout()
    fig.savefig(FIG/"fig_split_volume.png", dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    modality_example(); stats_plot(); split_volume_plot()
    print("saved dataset figures")
