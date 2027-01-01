from __future__ import annotations
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

PROJECT = Path(__file__).resolve().parents[1]
FIG = PROJECT / "results" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial"]
plt.rcParams["axes.unicode_minus"] = False
NAVY="#0B1F33"; TEAL="#0E7C86"; ORANGE="#F2A541"; CORAL="#E45756"; GREEN="#2A9D8F"; MUTED="#6B7C93"; LIGHT="#F5F7FA"


def box(ax, x, y, w, h, title, sub="", fc="#E8F4F5", ec=TEAL, tc=NAVY, fs=12, sfs=9):
    p = FancyBboxPatch((x-w/2, y-h/2), w, h, boxstyle="round,pad=0.012,rounding_size=0.035",
                       linewidth=1.6, edgecolor=ec, facecolor=fc)
    ax.add_patch(p)
    if sub:
        ax.text(x, y+h*0.16, title, ha="center", va="center", fontsize=fs, color=tc, weight="bold")
        ax.text(x, y-h*0.22, sub, ha="center", va="center", fontsize=sfs, color=MUTED)
    else:
        ax.text(x, y, title, ha="center", va="center", fontsize=fs, color=tc, weight="bold")


def arrow(ax, x1, y1, x2, y2, color=MUTED, lw=1.8, style="-|>", rad=0.0):
    a = FancyArrowPatch((x1,y1),(x2,y2), arrowstyle=style, mutation_scale=14, linewidth=lw,
                        color=color, connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(a)


def save(fig, name):
    fig.savefig(FIG/name, dpi=260, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def mlp():
    fig, ax = plt.subplots(figsize=(13.2, 3.2), facecolor="white")
    ax.set_xlim(0, 13.2); ax.set_ylim(0, 3.2); ax.axis("off")
    box(ax, 1.25, 1.65, 1.85, 1.15, "输入", "3×128×128\n= 49,152 维", fc="#EEF3F7", ec=MUTED, fs=12)
    box(ax, 4.05, 1.65, 2.35, 1.15, "全连接 512", "BN + ReLU + Dropout(0.3)", fc="#FDF1E1", ec=ORANGE, fs=12)
    box(ax, 6.8, 1.65, 2.35, 1.15, "全连接 256", "BN + ReLU + Dropout(0.3)", fc="#FDF1E1", ec=ORANGE, fs=12)
    box(ax, 9.55, 1.65, 2.35, 1.15, "全连接 16,384", "逐像素 logit", fc="#E8F4F5", ec=TEAL, fs=12)
    box(ax, 12.0, 1.65, 1.65, 1.15, "输出", "1×128×128\nSigmoid", fc="#EAF6EF", ec=GREEN, fs=12)
    for x1,x2 in [(2.18,2.87),(5.23,5.62),(7.98,8.37),(10.73,11.17)]:
        arrow(ax, x1, 1.65, x2, 1.65)
    ax.text(6.6, 2.75, "MLP 基线：将整幅图像展平后经多层感知机直接回归分割图", ha="center", fontsize=13.5, color=NAVY, weight="bold")
    ax.text(6.6, 0.42, "参数量 29.51 M ｜ 无局部权重共享、无空间归纳偏置 ｜ 用作最弱基线", ha="center", fontsize=10.5, color=MUTED)
    save(fig, "fig_arch_mlp.png")


def cnn():
    fig, ax = plt.subplots(figsize=(13.4, 3.5), facecolor="white")
    ax.set_xlim(0, 13.1); ax.set_ylim(0, 3.5); ax.axis("off")
    items = [
        (0.95, 1.55, "输入", "3×128×128", "#EEF3F7", MUTED, 11),
        (2.85, 1.55, "卷积块 1", "32 ch, 128²", "#E8F4F5", TEAL, 11),
        (4.75, 1.55, "卷积块 2", "64 ch, 64²", "#E8F4F5", TEAL, 11),
        (6.65, 1.55, "卷积块 3", "128 ch, 32²", "#E8F4F5", TEAL, 11),
        (8.55, 1.55, "卷积块 4", "256 ch, 16²", "#E8F4F5", TEAL, 11),
        (10.45, 1.35, "1×1 卷积", "1 ch, 16²", "#FDF1E1", ORANGE, 11),
        (12.15, 1.35, "上采样", "128×128", "#EAF6EF", GREEN, 11),
    ]
    for x,w,t,s,fc,ec,fs in items:
        box(ax, x, 1.85, w, 1.05, t, s, fc=fc, ec=ec, fs=fs, sfs=8.5)
    xs=[(1.73,2.07),(3.63,3.97),(5.53,5.87),(7.43,7.77),(9.33,9.77),(11.13,11.47)]
    for x1,x2 in xs:
        arrow(ax, x1, 1.85, x2, 1.85)
    for x in [3.8,5.7,7.6,9.5]:
        ax.text(x, 1.14, "↓ MaxPool 2×2", ha="center", fontsize=8.5, color=MUTED)
    ax.text(6.5, 3.02, "CNN 基线：仅编码器 + 1×1 分类头，无跳跃连接", ha="center", fontsize=13.5, color=NAVY, weight="bold")
    ax.text(6.5, 0.42, "参数量 1.17 M ｜ 末端空间分辨率仅 16×16，边界较粗糙，用于对照“编码器-解码器”结构的必要性", ha="center", fontsize=10.2, color=MUTED)
    save(fig, "fig_arch_cnn.png")


def unet():
    fig, ax = plt.subplots(figsize=(13.2, 6.6), facecolor="white")
    ax.set_xlim(0, 13.2); ax.set_ylim(0, 6.6); ax.axis("off")
    # encoder boxes
    enc = [(1.5, 5.3, 1.7, 0.75, "128²×32", "输入 3ch"), (3.1, 4.15, 1.55, 0.72, "64²×64", "Down×2"),
           (4.7, 3.0, 1.4, 0.70, "32²×128", "Down×2"), (6.2, 1.95, 1.25, 0.68, "16²×256", "Down×2"),
           (7.6, 1.0, 1.15, 0.66, "8²×512", "瓶颈")]
    dec = [(9.2, 1.95, 1.25, 0.68, "16²×256", "Up + skip"), (10.6, 3.0, 1.4, 0.70, "32²×128", "Up + skip"),
           (11.9, 4.15, 1.55, 0.72, "64²×64", "Up + skip"), (12.4, 5.3, 1.45, 0.75, "128²×32", "输出 1ch")]
    for x,y,w,h,t,s in enc:
        box(ax, x, y, w, h, t, s, fc="#E8F4F5", ec=TEAL, fs=11, sfs=8)
    for x,y,w,h,t,s in dec:
        box(ax, x, y, w, h, t, s, fc="#FDF1E1", ec=ORANGE, fs=11, sfs=8)
    # arrows encoder down
    for i in range(len(enc)-1):
        arrow(ax, enc[i][0]+0.35, enc[i][1]-0.2, enc[i+1][0]-0.1, enc[i+1][1]+0.3, color=TEAL)
    # bottleneck to decoder
    arrow(ax, 8.2, 1.0, 8.55, 1.45, color=MUTED)
    # decoder up
    for i in range(len(dec)-1):
        arrow(ax, dec[i][0]+0.3, dec[i][1]+0.28, dec[i+1][0]-0.15, dec[i+1][1]-0.28, color=ORANGE)
    # skip connections
    for i in range(4):
        x1,y1 = enc[i][0], enc[i][1]+0.38
        x2,y2 = dec[3-i][0], dec[3-i][1]+0.38
        arrow(ax, x1, y1, x2, y2, color=GREEN, lw=1.5, rad=0.0)
    ax.text(6.6, 6.28, "U-Net：编码器-解码器 + 跳跃连接（skip connections）", ha="center", fontsize=14.5, color=NAVY, weight="bold")
    ax.text(6.6, 0.28, "4 次下采样 / 4 次上采样 ｜ 参数量 7.85 M ｜ 跳跃连接把高分辨率纹理直接送到对应解码层", ha="center", fontsize=10.3, color=MUTED)
    # legend
    ax.plot([1.0,1.4],[0.95,0.95], color=TEAL, lw=2); ax.text(1.5,0.95,"编码路径", fontsize=9, va="center", color=MUTED)
    ax.plot([1.0,1.4],[0.62,0.62], color=ORANGE, lw=2); ax.text(1.5,0.62,"解码路径", fontsize=9, va="center", color=MUTED)
    ax.plot([4.0,4.4],[0.95,0.95], color=GREEN, lw=2); ax.text(4.5,0.95,"跳跃连接", fontsize=9, va="center", color=MUTED)
    save(fig, "fig_arch_unet.png")


if __name__ == "__main__":
    mlp(); cnn(); unet(); print("saved architecture figures")
