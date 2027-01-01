from __future__ import annotations
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

PROJECT = Path(__file__).resolve().parents[1]
FIG = PROJECT / "results" / "figures"
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial"]
plt.rcParams["axes.unicode_minus"] = False
NAVY="#0B1F33"; TEAL="#0E7C86"; ORANGE="#F2A541"; CORAL="#E45756"; GREEN="#2A9D8F"; MUTED="#6B7C93"

def box(ax,x,y,w,h,num,title,sub,fc="#E8F4F5",ec=TEAL):
    p=FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle="round,pad=0.015,rounding_size=0.05",
                     linewidth=1.5,edgecolor=ec,facecolor=fc)
    ax.add_patch(p)
    ax.text(x-w/2+0.18,y+h/2-0.22,num,fontsize=9,color="white",ha="center",va="center",
            bbox=dict(boxstyle="circle,pad=0.22",fc=ec,ec="none"))
    ax.text(x,y+0.16,title,ha="center",va="center",fontsize=11.5,color=NAVY,weight="bold")
    ax.text(x,y-0.36,sub,ha="center",va="center",fontsize=8.1,color=MUTED,linespacing=1.35)

def arrow(ax,x1,y1,x2,y2):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle="-|>",mutation_scale=14,color=MUTED,lw=1.6))

fig,ax=plt.subplots(figsize=(13.2,5.7),facecolor="white")
ax.set_xlim(0,13.2); ax.set_ylim(0,5.7); ax.axis("off")
box(ax,1.35,4.15,2.15,1.35,"1","数据读取","ISLES-2022：250 例\nFLAIR / DWI / ADC\n+ 专家 mask","#EEF3F7",MUTED)
box(ax,4.25,4.15,2.35,1.35,"2","统一空间网格","以 mask 为参考网格\n线性 / 最近邻重采样\n0.71 mm → 2 mm","#E8F4F5",TEAL)
box(ax,7.15,4.15,2.25,1.35,"3","逐例鲁棒归一化","各模态 1%–99% 分位\n截断并缩放到 [0,1]\n背景保持为 0","#FDF1E1",ORANGE)
box(ax,10.1,4.15,2.45,1.35,"4","标准化切片","轴位切片 → 128×128\n共 15,684 张切片\n4,822 张正切片","#E8F4F5",TEAL)
box(ax,3.1,1.55,3.0,1.35,"5","患者级划分 + 防泄漏","7 : 1.5 : 1.5（175 / 37 / 38）\n按病灶体积四分位分层\n同一患者不跨子集","#EAF6EF",GREEN)
box(ax,7.9,1.55,3.4,1.35,"6","训练期增强","随机水平翻转、±10° 旋转\n0.9–1.1 缩放、±10% 强度\n仅对训练集进行","#FDF1E1",ORANGE)
arrow(ax,2.43,4.15,3.07,4.15); arrow(ax,5.43,4.15,6.03,4.15); arrow(ax,8.28,4.15,8.88,4.15)
arrow(ax,10.1,3.45,5.2,2.25)  # step 4 to step 5? maybe
arrow(ax,4.61,1.55,6.19,1.55)
ax.text(6.6,5.35,"数据获取与预处理流程：每一步都可复现、可追溯",ha="center",fontsize=14,color=NAVY,weight="bold")
ax.text(6.6,0.45,"说明：FLAIR 与 DWI/ADC 原生分辨率不同，统一重采样到专家标注网格，避免将 2 mm 的 DWI/ADC 人为上采样到高分辨率 FLAIR 网格。",ha="center",fontsize=9.3,color=MUTED)
fig.savefig(FIG/"fig_pipeline.png",dpi=260,bbox_inches="tight",facecolor="white")
plt.close(fig)
print("saved pipeline")
