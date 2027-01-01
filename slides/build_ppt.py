from __future__ import annotations
import json, math
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from ppt_helpers import *

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / "results"
FIG = RESULTS / "figures"
DELIV = PROJECT / "deliverables"
DELIV.mkdir(exist_ok=True)
MODELS = ["mlp", "cnn", "unet"]
COLORS = {"MLP": CORAL, "CNN": ORANGE, "UNet": TEAL}


def J(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def fmt(x, n=3):
    return f"{x:.{n}f}"


def mean_std(m, key):
    v = m["test"][key]
    return f"{v['mean']:.3f} ± {v['std']:.3f}"


def build():
    summary = J(PROJECT / "data" / "dataset_summary.json")
    split = J(PROJECT / "data" / "splits.json")
    metrics = {m: J(RESULTS / f"metrics_{m}.json") for m in MODELS}
    times = J(RESULTS / "training_times.json")
    comparisons = J(RESULTS / "comparisons.json")
    bins = J(RESULTS / "volume_bins.json")
    best = max(MODELS, key=lambda m: metrics[m]["test"]["dice"]["mean"])
    bm = metrics[best]
    st = summary["stats"]
    best_name = "U-Net" if best == "unet" else best.upper()
    LABELS = {"mlp": "MLP", "cnn": "CNN", "unet": "U-Net"}
    times_min = {m: times[m] / 60.0 for m in MODELS}

    prs = Presentation()
    prs.slide_width = Inches(13.333); prs.slide_height = Inches(7.5)

    # ---------------- Slide 1: title ----------------
    s = new_slide(prs, NAVY)
    # decorative rings and blocks
    for (x, y, w, h, col) in [(9.1, -1.6, 5.8, 5.8, NAVY2), (10.15, -0.55, 3.7, 3.7, RGBColor(15, 46, 63))]:
        ring = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
        ring.fill.background(); ring.line.color.rgb = RGBColor(28, 86, 99); ring.line.width = Pt(1.2)
        ring.shadow.inherit = False
    add_rect(s, 0.85, 0.72, 0.42, 0.42, TEAL2)
    add_text(s, 0.85, 0.72, 0.42, 0.42, "N", 15, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    add_text(s, 1.38, 0.75, 5.0, 0.32, "NEUROSEG · STROKE LESION AI", 10.5, RGBColor(143, 201, 208), True)
    add_text(s, 0.85, 1.55, 10.8, 1.45, "脑卒中病灶\n自动分割与测量", 36, WHITE, True, line_spacing=1.15)
    add_text(s, 0.88, 3.05, 10.6, 0.75, "基于 ISLES-2022 多模态 MRI 的 MLP / CNN / U-Net 对比实验", 15.5, RGBColor(184, 208, 223))
    # tags
    tags = ["250 例 · 3 模态", "7.0 : 1.5 : 1.5 患者级划分", "Dice / IoU / Precision / Recall", "网站 + 小程序"]
    x = 0.85
    for t in tags:
        w = 0.14 * len(t) + 0.35
        pill = add_rect(s, x, 4.05, w, 0.34, RGBColor(18, 54, 75), line=RGBColor(45, 92, 110))
        tf = pill.text_frame; tf.clear(); tf.margin_left = 0; tf.margin_right = 0; tf.margin_top = 0; tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = t; set_font(r, 9.5, RGBColor(216, 233, 243))
        x += w + 0.12
    add_line(s, 0.85, 5.55, 6.4, 5.55, TEAL2, 1.2)
    add_text(s, 0.85, 5.75, 6.0, 0.3, "人工智能与计算科学 A · 期末考核（题目三 拓展题）", 11.5, RGBColor(188, 212, 226))
    add_text(s, 0.85, 6.15, 7.0, 0.3, "汇报人：丁俊毅 · 1120260492", 12, WHITE, True)
    add_text(s, 0.85, 6.55, 7.0, 0.3, "2027 年 1 月", 10.5, RGBColor(140, 176, 196))
    add_text(s, 10.3, 6.65, 2.4, 0.35, "NeuroSeg · 2027", 9, RGBColor(90, 130, 150), False, PP_ALIGN.RIGHT)
    add_notes(s, "开场：本课题围绕智慧医学中的脑卒中病灶分割，使用 ISLES-2022 多模态 MRI 数据，完整走通数据、模型、评价、展示四个环节。汇报重点不是只给一个分数，而是说明为什么这样处理数据、为什么选这三种模型、如何保证比较公平，以及结果说明了什么。")

    # ---------------- Slide 2: route ----------------
    s = new_slide(prs)
    add_header(s, "汇报路线", "五个部分：从临床问题到可交互系统", "ROADMAP", 2)
    cards = [
        ("01", "背景与任务", "卒中病灶分割的临床意义\n任务定义与数据来源"),
        ("02", "数据与预处理", "分辨率差异、长尾分布\n患者级划分与防泄漏"),
        ("03", "模型与训练", "MLP / CNN / U-Net\n统一损失、优化器与预算"),
        ("04", "结果与误差", "Dice / IoU / Precision / Recall\n阈值、置信区间、失败模式"),
        ("05", "系统与总结", "网站与小程序展示\n局限、改进与结论"),
    ]
    x = 0.62
    for i, (num, title, desc) in enumerate(cards):
        add_rect(s, x, 1.55, 2.32, 2.75, SOFT if i % 2 == 0 else RGBColor(251, 244, 233))
        add_text(s, x + 0.18, 1.72, 0.55, 0.45, num, 18, TEAL if i % 2 == 0 else ORANGE, True)
        add_text(s, x + 0.18, 2.25, 1.95, 0.4, title, 14, NAVY, True)
        add_text(s, x + 0.18, 2.75, 1.98, 1.3, desc, 9.3, MUTED, False, line_spacing=1.35)
        if i < 4:
            add_line(s, x + 2.36, 2.9, x + 2.56, 2.9, RGBColor(180, 194, 208), 1.2)
        x += 2.48
    add_rect(s, 0.62, 4.75, 12.08, 1.25, NAVY)
    add_text(s, 0.92, 4.93, 11.5, 0.32, "核心问题", 10, RGBColor(143, 201, 208), True)
    add_text(s, 0.92, 5.25, 11.5, 0.55, "同样的数据与训练预算，结构先验（局部性、多尺度、跳跃连接）能带来多少收益？", 16.5, WHITE, True)
    add_text(s, 0.62, 6.25, 12.0, 0.35, "主线：先把数据与评价协议做严谨，再比较模型；最后把结果做成可复现、可交互的网站 / 小程序。", 11, MUTED)
    add_footer(s, 2)
    add_notes(s, "先给听众一张地图：第一部分说明为什么做，第二部分说明数据怎么处理，第三部分讲三种模型与公平训练，第四部分给结果和误差，第五部分展示网站/小程序并总结。核心问题是：在相同预算下，结构先验值多少。")

    # ---------------- Slide 3: background ----------------
    s = new_slide(prs)
    add_header(s, "背景：为什么做病灶分割", "缺血性卒中影像评估需要“定位 + 定量 + 可重复”", "BACKGROUND", 3)
    cols = [
        ("临床需求", "卒中起病急、致残率高。病灶的位置、体积与边界直接影响诊断分型、治疗决策与预后判断。"),
        ("影像特点", "FLAIR 对水肿敏感，DWI 在超急性期显示细胞毒性水肿，ADC 辅助判断梗死核心；三序列互补。"),
        ("技术痛点", "人工逐层勾画耗时、观察者间差异大；病灶形态不规则、体积跨度大，传统方法难以稳定量化。"),
    ]
    for i, (t, d) in enumerate(cols):
        x = 0.62 + i * 4.08
        add_rect(s, x, 1.38, 3.86, 1.55, SOFT if i != 1 else RGBColor(251, 244, 233))
        add_text(s, x + 0.18, 1.5, 3.5, 0.35, t, 13.5, NAVY, True)
        add_text(s, x + 0.18, 1.9, 3.5, 0.95, d, 9.2, MUTED, False, line_spacing=1.32)
    add_text(s, 0.62, 3.15, 12.0, 0.35, "任务：输入同一患者的三模态 MRI，输出与专家标注一致的病灶二值 mask", 14, TEAL, True)
    add_picture(s, FIG/"fig_modalities.png", 0.95, 3.55, w=10.8)
    add_text(s, 0.62, 6.68, 12.0, 0.30, "图：ISLES-2022 病例 0001 的代表性轴位层面。病灶在 FLAIR 上呈高信号，DWI/ADC 提供互补对比；红色为专家标注。", 8.7, MUTED)
    add_footer(s, 3)
    add_notes(s, "背景讲三件事：临床需要、影像为什么能用、人工勾画为什么难。这里不堆砌流行病学数字，重点是说明任务本身有价值。下面这张真实的 ISLES 图像能让听众直观看到：病灶往往不大、边界不规则，而且三种序列提供互补信息。")

    # ---------------- Slide 4: dataset ----------------
    s = new_slide(prs)
    add_header(s, "数据集：ISLES-2022 多中心多模态 MRI", "250 例专家标注病例，公开、可引用、适合课程复现", "DATASET", 4)
    kpis = [("250", "例病例"), ("3", "个卒中中心"), (f"{st['total_slices']:,}", "张轴位切片"), ("3", "例空病灶病例")]
    for i, (v, lab) in enumerate(kpis):
        x = 0.62 + i * 3.02
        add_rect(s, x, 1.35, 2.82, 1.0, SOFT)
        add_text(s, x + 0.16, 1.45, 1.6, 0.45, v, 22, TEAL, True)
        add_text(s, x + 0.16, 1.92, 2.4, 0.25, lab, 9.3, MUTED)
    add_text(s, 0.62, 2.55, 6.3, 0.35, "数据内容", 14, NAVY, True)
    rows = [
        ["任务", "缺血性卒中病灶像素级分割"],
        ["输入", "FLAIR / DWI (b=1000) / ADC（已去颅骨）"],
        ["标签", "专家手动勾画的病灶 mask（0/1）"],
        ["空间", "native space；未做跨病例配准，分辨率不一"],
        ["许可", "CC BY 4.0；arXiv:2206.06694"],
    ]
    add_table(s, 0.62, 2.95, 6.15, 2.6, ["项目", "说明"], rows, col_widths=[1.1, 5.0], font_size=9.3, header_size=9.5,
              first_col_bold=True, row_height=0.46, header_height=0.36)
    add_text(s, 7.15, 2.55, 5.5, 0.35, "为什么适合作为课程数据？", 14, NAVY, True)
    add_paragraphs(s, 7.15, 2.98, 5.35, 3.2, [
        ("公开且可复现：", "挑战赛训练集，250 例全部带专家标注，CC BY 4.0。"),
        ("多中心、多设备：", "3 个中心、3T/1.5T 扫描仪，存在真实域差异。"),
        ("三模态互补：", "FLAIR、DWI、ADC 同时提供解剖与弥散信息。"),
        ("规模适中：", "15,684 张轴位切片，适合在单卡 GPU 上完成三种方法对比。"),
        ("评价统一：", "同一份 mask 与同一患者级划分，比较客观。"),
    ], size=10.2, bullet="• ", bullet_color=TEAL, line_spacing=1.28, space_after=6)
    add_rect(s, 0.62, 5.95, 12.08, 0.72, RGBColor(251, 244, 233))
    add_text(s, 0.82, 6.08, 11.7, 0.45, "注意：数据是 native space，FLAIR 与 DWI/ADC 的分辨率并不一致；这直接决定了下一页的预处理策略。", 10.5, RGBColor(107, 74, 23), True)
    add_footer(s, 4)
    add_notes(s, "ISLES-2022 是 2022 年 ISLES 挑战赛的训练集，250 例，三中心，三模态，有专家 mask，许可 CC BY 4.0。选它是因为公开、规模适中、带标注，而且多中心能体现真实数据差异。这里埋一个伏笔：native space 和分辨率不一致，下一页专门讲。")

    # ---------------- Slide 5: data inspection ----------------
    s = new_slide(prs)
    add_header(s, "数据检查：三个必须处理的事实", "预处理不是“随便 resize”，而是由数据本身决定的", "DATA CHECK", 5)
    cards = [
        ("1", "分辨率不一致", "FLAIR：281×352×352，约 0.71 mm\nDWI/ADC/mask：112×112×73，2 mm", "若把 DWI/ADC 上采样到 FLAIR 网格，会制造虚假细节、增加计算量。→ 以 mask 网格为统一参考。", TEAL, SOFT),
        ("2", "病灶体积长尾", f"均值 {st['lesion_volume_ml']['mean']:.1f} mL\n中位数 {st['lesion_volume_ml']['median']:.1f} mL；最大 {st['lesion_volume_ml']['max']:.0f} mL", "少数极大病灶会拉高均值；划分必须分层，结果要同时报告均值与方差、并按体积分层分析。", ORANGE, RGBColor(251, 244, 233)),
        ("3", "类别不平衡", f"正切片 {st['positive_slices']:,} / {st['total_slices']:,}（{100*st['positive_slices']/st['total_slices']:.1f}%）\n像素级病灶占比更低", "只用 CE 会偏向背景；需加权采样 + BCE/Dice 组合损失，并关注 Recall 与 Precision 的平衡。", CORAL, RGBColor(253, 239, 239)),
    ]
    for i, (num, title, metric, conclusion, col, fill) in enumerate(cards):
        x = 0.62 + i * 4.08
        add_rect(s, x, 1.35, 3.86, 3.45, fill)
        add_text(s, x + 0.2, 1.5, 0.45, 0.45, num, 20, col, True)
        add_text(s, x + 0.65, 1.52, 3.0, 0.4, title, 14, NAVY, True)
        add_text(s, x + 0.2, 2.05, 3.45, 0.9, metric, 9.8, DARKTEXT, True, line_spacing=1.35)
        add_line(s, x + 0.2, 3.02, x + 3.55, 3.02, RGBColor(220, 230, 240), 0.8)
        add_text(s, x + 0.2, 3.12, 3.45, 1.45, conclusion, 9.3, MUTED, False, line_spacing=1.35)
    add_rect(s, 0.62, 5.15, 12.08, 1.15, NAVY)
    add_text(s, 0.9, 5.3, 2.5, 0.35, "这三条决定了：", 10.5, RGBColor(143, 201, 208), True)
    add_text(s, 2.8, 5.28, 9.6, 0.75, "统一 mask 网格 · 逐例归一化 · 128×128 切片 · 患者级分层划分 · 加权采样 · BCE + Dice", 14, WHITE, True)
    add_text(s, 0.62, 6.55, 12.0, 0.3, "注：上述分辨率为病例 0001 的示例；不同中心、不同设备的矩阵大小会变化，因此统一重采样到 mask 网格并缩放到 128×128。", 8.5, MUTED)
    add_footer(s, 5)
    add_notes(s, "这一页解释为什么预处理必须这么设计。第一，FLAIR 与 DWI 原生分辨率不同，不能直接叠在一起；我们选 mask 网格做参考，因为标签定义了评价目标。第二，病灶体积跨度极大，长尾明显，所以划分要按体积分层，报告要看均值和方差。第三，切片级正样本只有三成，像素级更不平衡，所以需要加权采样和组合损失。")

    # ---------------- Slide 6: pipeline ----------------
    s = new_slide(prs)
    add_header(s, "预处理：六步，可追溯、无跨病例泄漏", "所有中间产物落盘；每个参数都能在代码中对应", "PIPELINE", 6)
    add_picture(s, FIG/"fig_pipeline.png", 0.62, 1.28, w=11.95)
    add_text(s, 0.62, 6.68, 12.0, 0.30, "关键点：逐例 1%–99% 分位归一化，不使用测试集统计量；mask 用最近邻；训练期增强只在训练集进行。", 9.4, MUTED)
    add_footer(s, 6)
    add_notes(s, "预处理六步：读数据、统一网格、归一化、切 128×128、患者级划分、训练期增强。每一步的细节都在代码里：canonical 方向、线性/最近邻重采样、1%–99% 分位截断、固定随机种子。强调两点：归一化是逐例的，没有用测试集统计量；mask 是最近邻，保证还是 0/1。")

    # ---------------- Slide 7: split ----------------
    s = new_slide(prs)
    add_header(s, "患者级划分：7.0 : 1.5 : 1.5", "同一患者的所有切片只属于一个子集；按病灶体积四分位分层", "SPLIT", 7)
    add_picture(s, FIG/"fig_split_volume.png", 0.55, 1.45, w=6.2)
    add_text(s, 0.62, 5.15, 6.0, 0.7, "测试集 38 例（37 例有病灶、1 例空病灶）完全留出；验证集 37 例用于检查点与阈值选择。", 9.8, MUTED, False, line_spacing=1.3)
    add_text(s, 7.05, 1.4, 5.4, 0.35, "各子集规模", 13.5, NAVY, True)
    rows = []
    for name, key, label in [("train", "train", "训练集"), ("val", "val", "验证集"), ("test", "test", "测试集")]:
        rows.append([label, str(split["counts"][name]), f"{100*split['counts'][name]/250:.1f}%", f"{split['volume_summary'][name]['lesion_slices']:,}", f"{split['volume_summary'][name]['mean']:.1f}"])
    add_table(s, 7.05, 1.85, 5.55, 1.75, ["子集", "病例", "占比", "阳性切片", "平均体积"], rows, col_widths=[1.1, 0.8, 0.8, 1.2, 1.1], font_size=9.5, header_size=9.2,
              first_col_bold=True, row_height=0.38, header_height=0.36)
    add_paragraphs(s, 7.05, 3.85, 5.5, 2.35, [
        ("防泄漏：", "同一患者的所有切片只出现在一个子集，避免相邻层面泄漏。"),
        ("分层：", "按病灶体积四分位分层，避免某个子集偏向极大或极小病灶。"),
        ("验证集用途：", "检查点选择、阈值搜索；测试集只做最终评估。"),
    ], size=10.2, bullet="• ", bullet_color=TEAL, line_spacing=1.25, space_after=8)
    add_rect(s, 7.05, 5.95, 5.55, 0.72, SOFT)
    add_text(s, 7.23, 6.08, 5.2, 0.45, "随机种子：42；划分脚本与 JSON 均保存在 data/ 与 src/make_split.py。", 9.2, TEAL, True)
    add_footer(s, 7)
    add_notes(s, "划分是最容易被忽视、但最能体现严谨性的地方。250 例按 7:1.5:1.5 分成 175/37/38，按病灶体积四分位分层，固定 seed 42。验证集用来选检查点和阈值，测试集只在最后评估一次。这样后面的模型比较才有意义。")

    # ---------------- Slide 8: metrics ----------------
    s = new_slide(prs)
    add_header(s, "评价指标与协议：病例级聚合，避免“切片数偏差”", "先在每个病例内累计 TP/FP/FN/TN，再对病例取平均", "EVALUATION", 8)
    add_text(s, 0.62, 1.35, 5.6, 0.35, "五个指标", 13.5, NAVY, True)
    formulas = [
        ("Dice", "2TP / (2TP + FP + FN)"),
        ("IoU", "TP / (TP + FP + FN)"),
        ("Pixel Acc", "(TP + TN) / 全部体素"),
        ("Precision", "TP / (TP + FP)"),
        ("Recall", "TP / (TP + FN)"),
    ]
    y = 1.82
    for name, formula in formulas:
        add_rect(s, 0.62, y, 5.55, 0.58, SOFT if name != "Pixel Acc" else RGBColor(251, 244, 233))
        add_text(s, 0.78, y + 0.12, 1.25, 0.3, name, 10.5, TEAL if name != "Pixel Acc" else ORANGE, True)
        add_text(s, 2.0, y + 0.12, 4.0, 0.3, formula, 10.2, DARKTEXT)
        y += 0.67
    add_text(s, 0.62, 5.25, 5.6, 1.2, "Pixel Accuracy 在本任务中区分度很低：病灶像素占比小，即使 Dice 只有 0.3–0.6，PA 仍可高于 0.995。因此以 Dice / IoU 为主，Precision / Recall 解释多报与漏报。", 9.4, MUTED, False, line_spacing=1.35)
    # confusion matrix
    add_text(s, 6.9, 1.35, 5.5, 0.35, "混淆矩阵（病灶为正类）", 13.5, NAVY, True)
    cells = [
        ("TP", "预测阳性，真实阳性", 6.95, 1.85, 2.65, 1.25, RGBColor(234, 246, 241), GREEN),
        ("FP", "多报：预测阳性，真实阴性", 9.78, 1.85, 2.65, 1.25, RGBColor(253, 239, 239), CORAL),
        ("FN", "漏报：预测阴性，真实阳性", 6.95, 3.28, 2.65, 1.25, RGBColor(253, 239, 239), CORAL),
        ("TN", "预测阴性，真实阴性", 9.78, 3.28, 2.65, 1.25, RGBColor(234, 246, 241), GREEN),
    ]
    for label, desc, x, y, w, h, fill, col in cells:
        add_rect(s, x, y, w, h, fill)
        add_text(s, x + 0.15, y + 0.15, 0.8, 0.4, label, 19, col, True)
        add_text(s, x + 0.15, y + 0.68, w - 0.3, 0.4, desc, 8.8, DARKTEXT)
    add_rect(s, 6.9, 4.82, 5.55, 1.5, NAVY)
    add_text(s, 7.08, 4.97, 5.1, 0.3, "协议要点", 10, RGBColor(143, 201, 208), True)
    add_text(s, 7.08, 5.28, 5.15, 0.95, "阈值与检查点在验证集选择；测试集只评估一次；报告 95% bootstrap CI 与配对 Wilcoxon 检验。", 11.2, WHITE, True, line_spacing=1.3)
    add_footer(s, 8)
    add_notes(s, "指标公式很快，但协议更重要。每个病例先累计整个三维体积的 TP/FP/FN/TN 再算指标，最后对 38 例取平均，避免大病灶切片多导致权重失衡。检查点和阈值只在验证集选，测试集只评估一次。最后强调 PA 在本任务中虚高，不能只看 PA。")

    # ---------------- Slide 9: MLP ----------------
    s = new_slide(prs)
    add_header(s, "MLP 基线：把图像展平后直接回归分割图", "没有卷积、没有权重共享、没有空间归纳偏置", "MODEL 1 / 3", 9)
    add_picture(s, FIG/"fig_arch_mlp.png", 0.55, 1.32, w=12.2)
    cards = [
        ("原理", "49,152 维输入 → 512 → 256 → 16,384 个像素 logit；隐藏层使用 BN、ReLU、Dropout(0.3)。", TEAL, SOFT),
        ("为什么保留", "它是一个“有参数量、无图像先验”的对照：如果它明显更差，说明收益来自结构而不是模型容量。", ORANGE, RGBColor(251, 244, 233)),
        ("局限", "参数量 29.51 M，三者中最大；展平破坏二维邻域；同一个全连接权重要负责所有像素，边界难以精细。", CORAL, RGBColor(253, 239, 239)),
    ]
    for i, (title, desc, col, fill) in enumerate(cards):
        x = 0.62 + i * 4.08
        add_rect(s, x, 4.62, 3.86, 1.75, fill)
        add_text(s, x + 0.18, 4.75, 3.4, 0.32, title, 12, col, True)
        add_text(s, x + 0.18, 5.12, 3.45, 1.1, desc, 9.3, DARKTEXT, False, line_spacing=1.35)
    add_footer(s, 9)
    add_notes(s, "MLP 的做法很直接：把 3×128×128 展平成 49,152 维，过两层全连接，再输出 16,384 个像素。参数量 29.5M，是三者中最大的。保留它是为了做一个干净的对照：如果参数更多但效果更差，说明图像任务里结构先验比参数量更重要。")

    # ---------------- Slide 10: CNN ----------------
    s = new_slide(prs)
    add_header(s, "CNN 基线：有局部性，但没有解码器", "4 次池化到 16×16；1×1 卷积后直接上采样", "MODEL 2 / 3", 10)
    add_picture(s, FIG/"fig_arch_cnn.png", 0.55, 1.32, w=12.2)
    cards = [
        ("原理", "卷积局部连接 + 权重共享，池化扩大感受野；4 个卷积块提取由浅到深的多尺度特征。", TEAL, SOFT),
        ("优点", "参数量仅 1.17 M，训练最快；相比 MLP，已经具备图像局部性与一定的平移鲁棒性。", ORANGE, RGBColor(251, 244, 233)),
        ("局限", "没有解码器和跳跃连接，末端只有 16×16；上采样只是把粗网格放大，边界和小病灶容易丢失。", CORAL, RGBColor(253, 239, 239)),
    ]
    for i, (title, desc, col, fill) in enumerate(cards):
        x = 0.62 + i * 4.08
        add_rect(s, x, 4.85, 3.86, 1.55, fill)
        add_text(s, x + 0.18, 4.97, 3.4, 0.32, title, 12, col, True)
        add_text(s, x + 0.18, 5.35, 3.45, 0.95, desc, 9.3, DARKTEXT, False, line_spacing=1.35)
    add_footer(s, 10)
    add_notes(s, "CNN 比 MLP 多了局部连接和权重共享，但我们在结构上故意只保留编码器：下采样到 16×16 后用 1×1 卷积，再双线性上采样。它很轻，只有 1.17M 参数，但高分辨率细节在编码阶段已经丢失，所以边界会粗。这是为了和 U-Net 的跳跃连接形成对照。")

    # ---------------- Slide 11: U-Net ----------------
    s = new_slide(prs)
    add_header(s, "U-Net：编码器-解码器 + 跳跃连接", "在中等参数量下同时保留多尺度语义与高分辨率细节", "MODEL 3 / 3", 11)
    add_picture(s, FIG/"fig_arch_unet.png", 0.55, 1.35, w=7.95)
    add_rect(s, 8.75, 1.38, 3.95, 1.15, SOFT)
    add_text(s, 8.92, 1.48, 3.6, 0.3, "参数量", 9.6, MUTED)
    add_text(s, 8.92, 1.78, 3.6, 0.5, "7.85 M", 24, TEAL, True)
    add_text(s, 8.92, 2.28, 3.6, 0.22, "4 次下采样 / 4 次上采样", 8.7, MUTED)
    add_paragraphs(s, 8.75, 2.75, 3.95, 3.6, [
        ("编码器：", "逐级提取语义，扩大感受野。"),
        ("解码器：", "逐级恢复空间分辨率。"),
        ("跳跃连接：", "把同层高分辨率纹理直接拼接给解码器，这是边界精度的关键。"),
        ("选择理由：", "医学分割样本有限，结构先验比堆参数更有效；U-Net 是经典强基线。"),
    ], size=10.1, bullet="• ", bullet_color=TEAL, line_spacing=1.28, space_after=8)
    add_rect(s, 8.75, 6.05, 3.95, 0.65, RGBColor(251, 244, 233))
    add_text(s, 8.93, 6.17, 3.6, 0.4, "同一输入 / 同一损失 / 同一预算下比较", 9.1, RGBColor(107, 74, 23), True)
    add_footer(s, 11)
    add_notes(s, "U-Net 的关键是两条路径：编码器下采样得到语义，解码器上采样恢复分辨率；同层的跳跃连接把高分辨率特征直接送过去，所以边界比纯编码器的 CNN 好。参数量 7.85M，介于 MLP 和 CNN 之间，但结构先验更强。")

    # ---------------- Slide 12: training setup ----------------
    s = new_slide(prs)
    add_header(s, "统一训练设置：只改变网络结构", "控制变量，才能把差异归因于模型结构本身", "TRAINING", 12)
    rows = [
        ["输入", "3×128×128（FLAIR / DWI / ADC），逐例 [0,1] 归一化"],
        ["损失", "0.5 × BCEWithLogits(pos_weight=5) + 0.5 × Soft Dice"],
        ["优化器", "AdamW，lr=1e-3，weight decay=1e-4"],
        ["调度", "CosineAnnealingLR，T_max=15"],
        ["批大小 / 轮数", "32 / 15 epochs"],
        ["采样", "WeightedRandomSampler：正切片×5，含脑负切片×1，空切片×0.2"],
        ["增强", "水平翻转、±10° 旋转、0.9–1.1 缩放、±10% 强度缩放"],
        ["硬件 / 软件", "RTX 5070 Laptop 8 GB；PyTorch 2.9.1 + CUDA 12.8"],
    ]
    add_table(s, 0.62, 1.35, 7.15, 4.55, ["项目", "设置"], rows, col_widths=[1.35, 5.65], font_size=8.9, header_size=9.3,
              first_col_bold=True, row_height=0.48, header_height=0.36)
    add_rect(s, 8.05, 1.35, 4.65, 1.85, NAVY)
    add_text(s, 8.25, 1.5, 4.2, 0.3, "损失函数", 9.8, RGBColor(143, 201, 208), True)
    add_text(s, 8.25, 1.85, 4.25, 1.2, "L = 0.5 · BCE + 0.5 · (1 − Dice)\nDice = (2TP + ε)/(2TP + FP + FN + ε)", 12, WHITE, True, line_spacing=1.35)
    add_rect(s, 8.05, 3.4, 4.65, 2.5, SOFT)
    add_text(s, 8.25, 3.55, 4.2, 0.32, "为什么这样组合？", 11.5, TEAL, True)
    add_text(s, 8.25, 3.95, 4.2, 1.8, "BCE 提供稳定的逐像素梯度，Dice 直接优化区域重叠；pos_weight=5 提高病灶像素权重，Soft Dice 抑制“只召回、不精确”。\n\n每个 epoch 结束在验证集评估并保存检查点；训练后比较 best / last 的验证集最优 Dice。", 9.1, DARKTEXT, False, line_spacing=1.35)
    add_text(s, 0.62, 6.12, 12.0, 0.3, "固定随机种子 42；数据划分、检查点、预测概率与逐病例指标全部落盘，可复现。", 9.2, MUTED)
    add_footer(s, 12)
    add_notes(s, "训练设置是控制变量：同一输入、同一损失、同一优化器、同一批大小和轮数。损失用 BCE 加 Soft Dice：BCE 稳，Dice 对类别不平衡更友好。采样也做了加权，正切片多采。检查点和阈值都在验证集选，最后比较 best 和 last，避免只凭一个检查点下结论。")

    # ---------------- Slide 13: curves ----------------
    s = new_slide(prs)
    add_header(s, "训练过程：损失下降，但验证集表现分化", "三个模型使用相同的数据与训练预算；曲线为实际日志", "TRAINING CURVES", 13)
    add_picture(s, FIG/"fig_training_curves.png", 0.55, 1.32, w=11.95)
    cards = [
        ("U-Net", f"验证集最优 Dice {metrics['unet']['val_best']['dice']:.3f}（阈值 {metrics['unet']['threshold']:.2f}）；训练损失最低，收敛最稳。", TEAL, SOFT),
        ("CNN", f"验证集最优 Dice {metrics['cnn']['val_best']['dice']:.3f}（阈值 {metrics['cnn']['threshold']:.2f}）；学习快、参数量小。", ORANGE, RGBColor(251, 244, 233)),
        ("MLP", f"验证集最优 Dice {metrics['mlp']['val_best']['dice']:.3f}（阈值 {metrics['mlp']['threshold']:.2f}）；空间重建能力不足。", CORAL, RGBColor(253, 239, 239)),
    ]
    for i, (title, desc, col, fill) in enumerate(cards):
        x = 0.62 + i * 4.08
        add_rect(s, x, 5.55, 3.86, 1.1, fill)
        add_text(s, x + 0.16, 5.64, 0.9, 0.3, title, 10.8, col, True)
        add_text(s, x + 1.05, 5.64, 2.65, 0.85, desc, 8.4, DARKTEXT, False, line_spacing=1.28)
    add_text(s, 0.62, 6.72, 11.8, 0.25, "注：验证集 Dice 在阈值 0.5 下计算；最终阈值在训练结束后单独搜索。", 8.2, MUTED)
    add_footer(s, 13)
    add_notes(s, "曲线有两个信息：第一，训练损失都下降，说明优化正常；第二，验证 Dice 分化明显。U-Net 最佳验证 Dice 约 0.56，CNN 约 0.51，MLP 只有 0.18 左右。MLP 的参数量最大但效果最差，这是结构先验缺失的直接证据。注意验证曲线有波动，所以我们保留 best 和 last 两个检查点，再用验证集选。")

    # ---------------- Slide 14: quantitative ----------------
    s = new_slide(prs)
    add_header(s, "定量结果：U-Net 在 Dice / IoU 上领先", "测试集 38 例，病例级均值 ± 标准差；测试集不参与调参", "TEST RESULTS", 14)
    rows = []
    for m in MODELS:
        rows.append([LABELS[m], f"{metrics[m]['checkpoint']} / {metrics[m]['threshold']:.2f}", mean_std(metrics[m], "dice"), mean_std(metrics[m], "iou"), mean_std(metrics[m], "precision"), mean_std(metrics[m], "recall"), f"{metrics[m]['params']/1e6:.2f} M"])
    add_table(s, 0.55, 1.32, 12.25, 1.72, ["方法", "检查点/阈值", "Dice ↑", "IoU ↑", "Precision ↑", "Recall ↑", "参数量"], rows,
              col_widths=[0.9, 1.5, 2.1, 2.0, 2.0, 2.0, 1.2], font_size=9.0, header_size=9.2,
              first_col_bold=True, row_height=0.37, header_height=0.34, highlight_rows=[2], align_center=True)
    add_picture(s, FIG/"fig_metrics_bar.png", 0.55, 3.35, w=7.2)
    add_rect(s, 8.1, 3.3, 4.7, 1.35, NAVY)
    add_text(s, 8.28, 3.43, 4.2, 0.3, "最佳模型：" + best_name, 9.5, RGBColor(143, 201, 208), True)
    add_text(s, 8.28, 3.75, 4.25, 0.75, f"Dice {bm['test']['dice']['mean']:.3f} ± {bm['test']['dice']['std']:.3f}\n95% CI {bm['test_dice_ci95'][0]:.3f}–{bm['test_dice_ci95'][1]:.3f}", 14, WHITE, True, line_spacing=1.25)
    add_rect(s, 8.1, 4.85, 4.7, 1.75, RGBColor(251, 244, 233))
    add_text(s, 8.28, 4.98, 4.2, 0.28, "读数提示", 9.3, RGBColor(107, 74, 23), True)
    add_text(s, 8.28, 5.28, 4.25, 1.2, f"Pixel Accuracy 为 {min(metrics[m]['test']['pixel_acc']['mean'] for m in MODELS):.4f}–{max(metrics[m]['test']['pixel_acc']['mean'] for m in MODELS):.4f}，区分度低；\n以 Dice / IoU 为主，Precision / Recall 解释多报与漏报。", 8.8, RGBColor(107, 74, 23), False, line_spacing=1.3)
    add_footer(s, 14)
    add_notes(s, "主结果：U-Net 的 Dice 最高，CNN 次之，MLP 很低。U-Net 的 Dice 约 0.57、IoU 约 0.45，Precision 和 Recall 也更均衡。注意 PA 都在 0.995 以上，几乎看不出差别，所以不能用 PA 排序。这里的测试集是 38 例，结果有方差，下一页看阈值，后面看置信区间和误差。")

    # ---------------- Slide 15: threshold ----------------
    s = new_slide(prs)
    add_header(s, "阈值不是 0.5：用验证集选，测试集不再改", "模型输出概率；阈值决定多少像素被判为病灶", "THRESHOLD", 15)
    add_picture(s, FIG/"fig_thresholds.png", 0.55, 1.35, w=6.5)
    rows = []
    for m in MODELS:
        rows.append([LABELS[m], f"{metrics[m]['threshold']:.2f}", f"{metrics[m]['val_best']['dice']:.3f}", f"{metrics[m]['test']['dice']['mean']:.3f}", f"{metrics[m]['test_at_0.5']['dice']['mean']:.3f}"])
    add_table(s, 7.3, 1.45, 5.5, 1.85, ["方法", "阈值", "Val Dice", "Test (Val 阈值)", "Test (0.5)"], rows,
              col_widths=[0.85, 0.75, 1.15, 1.35, 1.15], font_size=9.0, header_size=8.6,
              first_col_bold=True, row_height=0.38, header_height=0.48, align_center=True)
    add_text(s, 7.3, 3.55, 5.45, 0.35, "为什么要调阈值？", 12.5, NAVY, True)
    add_text(s, 7.3, 3.95, 5.45, 1.65, "病灶像素极少，模型在 0.5 阈值下可能偏向保守（Recall 低）或激进（Precision 低）。阈值改变会同时影响 Precision 与 Recall；在验证集上选 Dice 峰值，相当于在两者之间找平衡。", 9.4, MUTED, False, line_spacing=1.35)
    add_rect(s, 7.3, 5.55, 5.5, 1.0, SOFT)
    add_text(s, 7.48, 5.68, 5.15, 0.7, "检查点与阈值都只在验证集选择；测试集只评估一次，避免“看着测试集调参”。", 9.3, TEAL, True, line_spacing=1.3)
    add_footer(s, 15)
    add_notes(s, "阈值搜索是验证集做的：0.10 到 0.90，步长 0.05。每个模型选验证集 Dice 峰值对应的阈值，然后固定下来只测一次测试集。表里可以看到，验证阈值和 0.5 的测试 Dice 有差别，有的模型阈值更大，说明 0.5 不一定最优。这里也顺便说明为什么不能用测试集调阈值。")

    # ---------------- Slide 16: qualitative ----------------
    s = new_slide(prs)
    add_header(s, "定性结果：边界与形态的差异", "绿色为专家标注，彩色填充为模型预测；从测试集选小 / 中 / 大三例", "QUALITATIVE", 16)
    add_picture(s, FIG/"fig_qualitative.png", 0.55, 1.32, w=8.95)
    add_rect(s, 9.75, 1.38, 3.02, 1.65, SOFT)
    add_text(s, 9.92, 1.5, 2.7, 0.3, "观察 1", 9.2, TEAL, True)
    add_text(s, 9.92, 1.82, 2.7, 1.1, "U-Net 的预测更贴合边界，尤其在中等和大病灶上形态更完整。", 8.8, DARKTEXT, False, line_spacing=1.32)
    add_rect(s, 9.75, 3.18, 3.02, 1.65, RGBColor(251, 244, 233))
    add_text(s, 9.92, 3.3, 2.7, 0.3, "观察 2", 9.2, ORANGE, True)
    add_text(s, 9.92, 3.62, 2.7, 1.1, "CNN 预测呈块状，边界粗糙；它缺少解码器细节，但不会像 MLP 那样发散。", 8.8, DARKTEXT, False, line_spacing=1.32)
    add_rect(s, 9.75, 4.98, 3.02, 1.65, RGBColor(253, 239, 239))
    add_text(s, 9.92, 5.1, 2.7, 0.3, "观察 3", 9.2, CORAL, True)
    add_text(s, 9.92, 5.42, 2.7, 1.1, "MLP 预测弥散、碎片化；它缺少二维邻域，难以稳定定位边界。", 8.8, DARKTEXT, False, line_spacing=1.32)
    add_footer(s, 16)
    add_notes(s, "定性图和定量结果一致：U-Net 的轮廓最贴合绿色标注；CNN 形状块状，边界比较粗；MLP 的预测更弥散。这里选了小、中、大三种体积的测试病例，避免只展示容易的病例。注意每张图标题里的 Dice 是该病例的病例级 Dice，不是单切片 Dice。")

    # ---------------- Slide 17: error analysis ----------------
    s = new_slide(prs)
    add_header(s, "误差分析：小病灶更难，漏报与多报并存", "按病灶体积四分位分层，并看病例级 Dice 分布", "ERROR ANALYSIS", 17)
    add_picture(s, FIG/"fig_error_analysis.png", 0.55, 1.35, w=12.1)
    q1 = bins[0]; q4 = bins[-1]
    cards = [
        ("分层规律", f"最小体积组（Q1，≤{q1['hi']:.1f} mL）U-Net Dice={q1['unet']:.3f}；最大体积组（Q4，>{q4['lo']:.1f} mL）Dice={q4['unet']:.3f}。小病灶方差更大、更易漏检。", TEAL, SOFT),
        ("两类错误", "漏报：小病灶或信号弱，Recall 偏低；多报：预测向周围白质扩散，Precision 偏低。2D 切片缺少层间上下文，层间可能不连续。", CORAL, RGBColor(253, 239, 239)),
    ]
    for i, (title, desc, col, fill) in enumerate(cards):
        x = 0.62 + i * 6.08
        add_rect(s, x, 5.45, 5.82, 1.25, fill)
        add_text(s, x + 0.18, 5.58, 5.4, 0.3, title, 10.8, col, True)
        add_text(s, x + 0.18, 5.9, 5.45, 0.7, desc, 8.8, DARKTEXT, False, line_spacing=1.28)
    add_footer(s, 17)
    add_notes(s, "误差分析看两个维度：第一，按体积分层，小病灶的 Dice 更低、方差更大；大病灶更好但不是完美。第二，病例级 Dice 分布可以看到中位数和离群值。错误分两类：漏报和多报。2D 方法缺少层间上下文，也是误差来源之一。")

    # ---------------- Slide 18: paired stats ----------------
    s = new_slide(prs)
    add_header(s, "统计比较：差异是否稳定？", "配对 bootstrap 均值差、95% CI 与 Wilcoxon 符号秩检验", "STATISTICAL CHECK", 18)
    rows = []
    for c in comparisons:
        rows.append([f"{LABELS[c['a']]} − {LABELS[c['b']]}", f"{c['mean_diff']:+.3f}", f"{c['ci'][0]:+.3f} ~ {c['ci'][1]:+.3f}", f"{c['wins']} / {c['ties']} / {c['losses']}", f"{c['p_value']:.4f}"])
    add_table(s, 0.62, 1.5, 7.2, 2.3, ["比较", "均值差", "95% CI", "胜 / 平 / 负", "Wilcoxon p"], rows,
              col_widths=[1.55, 1.0, 2.05, 1.4, 1.2], font_size=9.6, header_size=9.2,
              first_col_bold=True, row_height=0.42, header_height=0.42, align_center=True)
    add_rect(s, 0.62, 4.05, 7.2, 2.0, RGBColor(251, 244, 233))
    add_text(s, 0.82, 4.18, 6.8, 0.3, "如何解读", 10.5, RGBColor(107, 74, 23), True)
    add_text(s, 0.82, 4.52, 6.75, 1.35, "n=38 的配对检验应谨慎解读：p 值只说明在该测试集上差异是否稳定，不等同于临床有效性。\n均值差与 95% CI 比单独的 p 值更重要；区间跨 0 时，不能断言差异稳定。", 9.3, RGBColor(107, 74, 23), False, line_spacing=1.35)
    add_text(s, 8.15, 1.45, 4.6, 0.35, "典型失败病例（U-Net）", 12.5, NAVY, True)
    meta = {c["case_id"]: c for c in summary["cases"]}
    worst = sorted([r for r in metrics["unet"]["per_case"] if meta[r["case_id"]]["lesion_volume_ml"] > 0], key=lambda r: r["dice"])[:3]
    yy = 1.9
    for r in worst:
        add_rect(s, 8.15, yy, 4.55, 0.95, SOFT)
        add_text(s, 8.3, yy + 0.1, 2.2, 0.3, r["case_id"].replace("sub-strokecase", "病例 #"), 9.6, NAVY, True)
        add_text(s, 10.5, yy + 0.1, 2.0, 0.3, f"Dice {r['dice']:.3f}", 9.6, TEAL, True, PP_ALIGN.RIGHT)
        add_text(s, 8.3, yy + 0.48, 4.2, 0.3, f"体积 {meta[r['case_id']]['lesion_volume_ml']:.1f} mL · Precision {r['precision']:.2f} · Recall {r['recall']:.2f}", 8.2, MUTED)
        yy += 1.05
    add_text(s, 8.15, 5.3, 4.55, 1.3, "失败模式集中在：小病灶、边界模糊、预测扩散或多发病灶。定性图与分层结果可以互相印证。", 9.2, MUTED, False, line_spacing=1.35)
    add_footer(s, 18)
    add_notes(s, "统计比较用配对 bootstrap 和 Wilcoxon。U-Net 相对 CNN、MLP 的均值差为正，置信区间和胜负数给出更直观的效应量。同时强调 n=38，p 值不要过度解读。右边列了三个最差病例，都是小病灶或边界模糊，和分层分析一致。")

    # ---------------- Slide 19: efficiency ----------------
    s = new_slide(prs)
    add_header(s, "效率与模型选择：不是参数量越大越好", "精度、参数量、训练时间的三角权衡", "EFFICIENCY", 19)
    add_picture(s, FIG/"fig_efficiency.png", 0.55, 1.35, w=11.85)
    cards = [
        ("U-Net", f"{metrics['unet']['params']/1e6:.2f} M · {times_min['unet']:.1f} min · Dice {metrics['unet']['test']['dice']['mean']:.3f}\n精度最高，成本中等。", TEAL, SOFT),
        ("CNN", f"{metrics['cnn']['params']/1e6:.2f} M · {times_min['cnn']:.1f} min · Dice {metrics['cnn']['test']['dice']['mean']:.3f}\n最轻、最快，但精度受限。", ORANGE, RGBColor(251, 244, 233)),
        ("MLP", f"{metrics['mlp']['params']/1e6:.2f} M · {times_min['mlp']:.1f} min · Dice {metrics['mlp']['test']['dice']['mean']:.3f}\n参数最多、精度最低。", CORAL, RGBColor(253, 239, 239)),
    ]
    for i, (title, desc, col, fill) in enumerate(cards):
        x = 0.62 + i * 4.08
        add_rect(s, x, 5.38, 3.86, 1.32, fill)
        add_text(s, x + 0.16, 5.48, 3.4, 0.28, title, 10.5, col, True)
        add_text(s, x + 0.16, 5.78, 3.55, 0.85, desc, 8.4, DARKTEXT, False, line_spacing=1.28)
    add_footer(s, 19)
    add_notes(s, "效率上，MLP 参数量最大但精度最低；CNN 最轻但精度上限低；U-Net 在 7.85M 参数、约 8 分钟训练下取得最高 Dice。所以模型选择不是参数量越大越好，而是结构先验和任务匹配更重要。")

    # ---------------- Slide 20: website ----------------
    s = new_slide(prs)
    add_header(s, "网站展示：把实验过程做成可浏览的 Dashboard", "Flask + 本地静态资源；离线可运行，不依赖 CDN", "DEPLOY · WEB", 20)
    if (FIG/"app_desktop.png").exists():
        add_picture(s, FIG/"app_desktop.png", 0.55, 1.32, w=7.0)
    else:
        add_rect(s, 0.55, 1.32, 8.1, 5.25, SOFT)
        add_text(s, 1.0, 3.5, 7.2, 0.4, "dashboard screenshot", 14, MUTED, True, PP_ALIGN.CENTER)
    cards = [
        ("8 个页面", "总览 / 数据集 / 模型 / 训练 / 结果 / 画廊 / 在线体验 / 下载"),
        ("真实结果", "指标、曲线、阈值、逐病例 CSV 全部来自实际训练与评估"),
        ("在线体验", "选择测试病例与模型，即时渲染叠加图并返回该病例指标"),
        ("可复现", "页面直接读取本地 JSON / PNG，后端固定随机种子与划分"),
    ]
    yy = 1.42
    for t, d in cards:
        add_rect(s, 7.85, yy, 4.9, 1.1, SOFT)
        add_text(s, 8.02, yy + 0.1, 4.4, 0.28, t, 10.5, TEAL, True)
        add_text(s, 8.02, yy + 0.41, 4.55, 0.62, d, 8.7, DARKTEXT, False, line_spacing=1.28)
        yy += 1.2
    add_text(s, 0.55, 6.78, 6.8, 0.22, "页面：本地 http://127.0.0.1:5000；截图来自实际运行。", 8.0, MUTED)
    add_footer(s, 20)
    add_notes(s, "网站用 Flask 做本地服务，所有图片和指标都在本地，不依赖 CDN。页面覆盖数据、模型、训练、结果、画廊和在线体验。在线体验读取测试集真实概率图，按模型阈值渲染叠加图并返回该病例的 Dice 等指标。")

    # ---------------- Slide 21: mini-program & architecture ----------------
    s = new_slide(prs)
    add_header(s, "小程序与系统架构：同一套 API，两个前端", "微信小程序源码位于 app/miniprogram；开发者工具导入即可运行", "DEPLOY · MINI PROGRAM", 21)
    # phone frame
    add_rect(s, 0.62, 1.35, 2.55, 5.35, NAVY)
    if (FIG/"app_mobile.png").exists():
        add_picture(s, FIG/"app_mobile.png", 0.72, 1.5, w=2.35)
    else:
        add_rect(s, 0.72, 1.5, 2.35, 4.9, SOFT)
    add_text(s, 0.72, 6.73, 2.35, 0.22, "移动端预览 · 在线体验", 7.5, RGBColor(143, 201, 208), False, PP_ALIGN.CENTER)
    # architecture flow
    steps = [
        ("数据层", "ISLES-2022 NIfTI + mask → 128×128 预处理切片 → 患者级 train/val/test", TEAL, SOFT),
        ("模型层", "3 个检查点：MLP / CNN / U-Net；测试集概率图 uint8 概率缓存", ORANGE, RGBColor(251, 244, 233)),
        ("服务层", "Flask API：/api/overview · /api/cases · /api/predict · /overlay/<model>/<cid>.png", TEAL, SOFT),
        ("展示层", "网站 8 页（响应式） + 微信小程序 5 页（总览/数据/模型/结果/体验）", GREEN, RGBColor(234, 246, 241)),
    ]
    yy = 1.35
    for i, (title, desc, col, fill) in enumerate(steps):
        add_rect(s, 3.55, yy, 9.2, 1.05, fill)
        add_text(s, 3.75, yy + 0.11, 1.2, 0.3, title, 10.5, col, True)
        add_text(s, 5.05, yy + 0.11, 7.5, 0.78, desc, 8.9, DARKTEXT, False, line_spacing=1.28)
        if i < 3:
            add_line(s, 8.1, yy + 1.07, 8.1, yy + 1.22, RGBColor(150, 170, 188), 1.4)
        yy += 1.2
    add_rect(s, 3.55, 6.18, 9.2, 0.55, RGBColor(251, 244, 233))
    add_text(s, 3.75, 6.28, 8.8, 0.35, "小程序：修改 utils/api.js 的 baseUrl 为本机 Flask 地址，并在开发者工具关闭域名校验。", 8.8, RGBColor(107, 74, 23), True)
    add_footer(s, 21)
    add_notes(s, "小程序和网站共用同一套 API。数据层负责预处理与划分；模型层保存三个检查点与测试集概率；服务层用 Flask 提供总览、病例列表、预测指标和叠加图；展示层是响应式网站和 5 个页面的微信小程序。小程序源码在 app/miniprogram，导入微信开发者工具，改 baseUrl、关闭域名校验即可运行。")

    # ---------------- Slide 22: limitations ----------------
    s = new_slide(prs)
    add_header(s, "局限与改进：把边界说清楚", "严谨不是“没有缺点”，而是知道结论在什么条件下成立", "LIMITATIONS", 22)
    add_text(s, 0.62, 1.35, 5.8, 0.35, "本实验的局限", 13.5, CORAL, True)
    add_paragraphs(s, 0.62, 1.8, 5.8, 4.8, [
        ("2D 切片：", "无层间上下文，层间可能不一致。"),
        ("单次划分：", "175/37/38；未做 5 折交叉验证。"),
        ("分辨率：", "128×128；细小病灶与边界可能被平滑。"),
        ("外部验证：", "未在其他中心或外部队列验证。"),
        ("评价维度：", "缺病灶级检测率、体积误差、HD95/ASSD。"),
        ("基线强度：", "MLP/CNN 未做超参搜索，仅控制变量。"),
    ], size=11.8, bullet="• ", bullet_color=CORAL, line_spacing=1.5, space_after=12)
    add_text(s, 6.95, 1.35, 5.8, 0.35, "可以怎么改进", 13.5, TEAL, True)
    add_paragraphs(s, 6.95, 1.8, 5.8, 4.8, [
        ("3D / nnU-Net：", "利用层间上下文，并做 5 折交叉验证。"),
        ("外部验证：", "在另一中心或外部队列报告性能与校准。"),
        ("更高分辨率：", "192×192 或原分辨率 patch + 边界损失。"),
        ("病灶级指标：", "检测率、体积误差、HD95/ASSD、不确定性。"),
        ("临床可解释：", "输出体积、边界与置信度，开展 Reader study。"),
        ("系统化：", "预处理、训练、评估、部署做成可复现 pipeline。"),
    ], size=11.8, bullet="• ", bullet_color=TEAL, line_spacing=1.5, space_after=12)
    add_rect(s, 0.62, 6.55, 12.08, 0.45, SOFT)
    add_text(s, 0.82, 6.64, 11.6, 0.3, "结论边界：本实验证明“在 ISLES-2022 单次患者级划分 + 2D 切片 + 128×128 网格”下，U-Net 优于两种基线；不能直接外推到 3D、全分辨率或临床场景。", 8.7, TEAL, True)
    add_footer(s, 22)
    add_notes(s, "这一页主动说局限：2D 切片、单次划分、128 分辨率、没有外部验证、缺病灶级指标、基线没做超参搜索。改进方向也对应这六点。最后一句是结论边界：我们的结论只在设定的实验条件下成立，不能直接外推到临床。")

    # ---------------- Slide 23: conclusion ----------------
    s = new_slide(prs)
    add_header(s, "结论：结构先验 + 严谨协议 > 单纯堆参数", "五句话总结本实验", "CONCLUSION", 23)
    points = [
        ("数据", "250 例 ISLES-2022，统一 mask 网格、逐例归一化、患者级 7:1.5:1.5 分层划分。"),
        ("模型", "MLP 29.5M、CNN 1.17M、U-Net 7.85M；统一损失、优化器、增强与 15 轮预算。"),
        ("结果", f"U-Net 测试 Dice {bm['test']['dice']['mean']:.3f} ± {bm['test']['dice']['std']:.3f}，IoU {bm['test']['iou']['mean']:.3f}；优于 CNN 与 MLP。"),
        ("协议", "阈值与检查点只在验证集选；测试集只评估一次；报告 CI 与配对检验。"),
        ("系统", "Flask 网站 8 页 + 微信小程序 5 页；在线体验加载真实测试病例输出。"),
    ]
    yy = 1.4
    for i, (t, d) in enumerate(points):
        add_rect(s, 0.62, yy, 8.55, 0.88, SOFT if i % 2 == 0 else RGBColor(249, 252, 254))
        add_text(s, 0.82, yy + 0.1, 0.35, 0.35, str(i+1), 15, TEAL, True)
        add_text(s, 1.25, yy + 0.12, 1.1, 0.3, t, 11, NAVY, True)
        add_text(s, 2.3, yy + 0.12, 6.65, 0.62, d, 9.2, DARKTEXT, False, line_spacing=1.25)
        yy += 1.0
    add_rect(s, 9.55, 1.4, 3.15, 4.75, NAVY)
    add_text(s, 9.78, 1.58, 2.7, 0.3, "一句话", 9.5, RGBColor(143, 201, 208), True)
    add_text(s, 9.78, 1.98, 2.72, 3.7, "在医学影像分割中，\n结构先验 + 严谨协议，\n比单纯增加参数量重要。", 14.2, WHITE, True, line_spacing=1.45)
    add_footer(s, 23)
    add_notes(s, "结论五句话：数据怎么处理、三个模型怎么比、U-Net 结果、协议怎么保证公平、系统怎么展示。最后一句是本实验最想传达的观点：在医学影像分割中，结构先验和严谨协议比单纯堆参数更重要。")

    # ---------------- Slide 24: references ----------------
    s = new_slide(prs)
    add_header(s, "参考文献与数据来源", "引用公开数据与经典方法，避免“无来源数字”", "REFERENCES", 24)
    refs = [
        ("[1]", "Petzsche M R H, de la Rosa E, Hanning U, et al. ISLES 2022: A multi-center magnetic resonance imaging stroke lesion segmentation dataset. arXiv:2206.06694, 2022."),
        ("[2]", "Ronneberger O, Fischer P, Brox T. U-Net: Convolutional Networks for Biomedical Image Segmentation. MICCAI, 2015."),
        ("[3]", "Isensee F, Jaeger P F, Kohl S A A, et al. nnU-Net: a self-configuring method for deep learning-based biomedical image segmentation. Nature Methods, 2021."),
        ("[4]", "Goodfellow I, Bengio Y, Courville A. Deep Learning. MIT Press, 2016."),
        ("[5]", "ISLES 2022 数据集说明：250 例、3 中心、FLAIR/DWI/ADC + 专家 mask，CC BY 4.0。"),
    ]
    yy = 1.45
    for num, ref in refs:
        add_text(s, 0.75, yy, 0.45, 0.3, num, 10.5, TEAL, True)
        add_text(s, 1.25, yy, 11.3, 0.7, ref, 10.2, DARKTEXT, False, line_spacing=1.35)
        yy += 1.0
    add_rect(s, 0.75, 6.2, 11.8, 0.55, SOFT)
    add_text(s, 0.95, 6.3, 11.4, 0.35, "数据许可：CC BY 4.0；本实验仅用于课程学习与研究，不用于临床诊断。", 9.2, TEAL, True)
    add_footer(s, 24)
    add_notes(s, "参考文献列了 ISLES 2022 数据论文、U-Net 原文、nnU-Net 和深度学习教材。数据来源和许可写清楚。答辩时如果有人问数据是否公开、是否合规，这一页可以回答。")

    # ---------------- Slide 25: thanks ----------------
    s = new_slide(prs, NAVY)
    for (x, y, w, h, col) in [(8.9, -1.7, 5.9, 5.9, NAVY2), (10.0, -0.6, 3.8, 3.8, RGBColor(15, 46, 63))]:
        ring = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
        ring.fill.background(); ring.line.color.rgb = RGBColor(28, 86, 99); ring.line.width = Pt(1.2)
        ring.shadow.inherit = False
    add_text(s, 0.85, 0.8, 5.5, 0.35, "NEUROSEG · STROKE LESION AI", 10, RGBColor(143, 201, 208), True)
    add_text(s, 0.85, 2.1, 9.5, 1.0, "谢谢 · Q&A", 44, WHITE, True)
    add_text(s, 0.88, 3.25, 9.6, 0.55, "代码、PPT、实验报告、网站与小程序均可现场演示", 16, RGBColor(184, 208, 223))
    add_line(s, 0.88, 4.25, 7.0, 4.25, TEAL2, 1.2)
    add_text(s, 0.88, 4.5, 8.0, 0.35, "汇报人：丁俊毅 · 1120260492", 12, WHITE, True)
    add_text(s, 0.88, 4.95, 8.0, 0.35, "人工智能与计算科学 A · 2027 年 1 月", 10.5, RGBColor(140, 176, 196))
    add_text(s, 10.4, 6.65, 2.4, 0.35, "NeuroSeg · 2027", 9, RGBColor(90, 130, 150), False, PP_ALIGN.RIGHT)
    add_notes(s, "结束页。邀请提问，并说明现场可以演示网站、小程序、训练日志和逐病例指标。")

    return prs, dict(summary=summary, split=split, metrics=metrics, times=times, comparisons=comparisons,
                     bins=bins, best=best, bm=bm, st=st, times_min=times_min)


if __name__ == "__main__":
    prs, _ = build()
    out = DELIV / "脑卒中病灶分割_期末汇报.pptx"
    prs.save(out)
    print("saved", out, "slides", len(prs.slides))

