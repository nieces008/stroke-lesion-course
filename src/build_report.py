from __future__ import annotations
import json
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
RESULTS = PROJECT / "results"
FIG = RESULTS / "figures"
DOCS = PROJECT / "docs"
DELIV = PROJECT / "deliverables"
DOCS.mkdir(exist_ok=True); DELIV.mkdir(exist_ok=True)
MODELS = ["mlp", "cnn", "unet"]


def J(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def main():
    summary = J(PROJECT / "data" / "dataset_summary.json")
    split = J(PROJECT / "data" / "splits.json")
    metrics = {m: J(RESULTS / f"metrics_{m}.json") for m in MODELS}
    times = J(RESULTS / "training_times.json")
    comps = J(RESULTS / "comparisons.json")
    bins = J(RESULTS / "volume_bins.json")
    best = max(MODELS, key=lambda m: metrics[m]["test"]["dice"]["mean"])
    bm = metrics[best]
    st = summary["stats"]
    label = {"mlp": "MLP", "cnn": "CNN", "unet": "U-Net"}
    tmin = {m: times[m] / 60 for m in MODELS}

    def ms(m, k):
        v = metrics[m]["test"][k]
        return f"{v['mean']:.3f} ± {v['std']:.3f}"

    metric_rows = "".join(
        f"<tr><td><b>{label[m]}</b></td><td>{metrics[m]['checkpoint']} / {metrics[m]['threshold']:.2f}</td>"
        f"<td>{ms(m,'dice')}</td><td>{ms(m,'iou')}</td><td>{ms(m,'pixel_acc')}</td>"
        f"<td>{ms(m,'precision')}</td><td>{ms(m,'recall')}</td><td>{metrics[m]['params']/1e6:.2f} M</td></tr>"
        for m in MODELS
    )
    split_rows = "".join(
        f"<tr><td>{lab}</td><td>{split['volume_summary'][key]['n']}</td>"
        f"<td>{split['volume_summary'][key]['lesion_slices']:,} / {split['volume_summary'][key]['total_slices']:,}</td>"
        f"<td>{split['volume_summary'][key]['mean']:.1f}</td><td>{split['volume_summary'][key]['median']:.1f}</td></tr>"
        for lab, key in [("训练集", "train"), ("验证集", "val"), ("测试集", "test")]
    )
    comp_rows = "".join(
        f"<tr><td>{label[c['a']]} − {label[c['b']]}</td><td>{c['mean_diff']:+.3f}</td>"
        f"<td>{c['ci'][0]:+.3f} ~ {c['ci'][1]:+.3f}</td><td>{c['wins']} / {c['ties']} / {c['losses']}</td><td>{c['p_value']:.4f}</td></tr>"
        for c in comps
    )

    html = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>实验报告 · 脑卒中病灶自动分割与测量</title>
<style>
@page{size:A4;margin:16mm 15mm 16mm 15mm}
*{box-sizing:border-box}
body{font-family:"Microsoft YaHei","SimSun",Arial,sans-serif;color:#12283e;margin:0;background:#fff;font-size:10.2pt;line-height:1.72}
.cover{height:245mm;display:flex;flex-direction:column;justify-content:flex-start;padding:58mm 6mm 0;border-top:8px solid #0E7C86}
.kicker{letter-spacing:2px;color:#0E7C86;font-weight:700;font-size:9pt}
h1{font-size:26pt;line-height:1.25;margin:8mm 0 2mm;color:#0B1F33}
.sub{font-size:13pt;color:#546B80;margin-bottom:10mm}
.meta{font-size:10.5pt;color:#3F566B;line-height:1.9}
.badge{display:inline-block;background:#EEF5F8;color:#0E7C86;border-radius:99px;padding:3px 10px;font-size:8.6pt;margin-right:6px}
.break{page-break-before:always}
h2{font-size:15pt;color:#0B1F33;margin:7mm 0 2mm;border-left:4px solid #0E7C86;padding-left:3mm;page-break-after:avoid}
h3{font-size:11.6pt;color:#12425a;margin:5mm 0 1.5mm;page-break-after:avoid}
p{margin:0 0 2.6mm;text-align:justify}
ul{margin:0 0 3mm 5mm;padding:0}
li{margin-bottom:1.4mm}
table{width:100%;border-collapse:collapse;font-size:8.6pt;margin:2mm 0 4mm}
th{background:#0E7C86;color:#fff;padding:5px 6px;text-align:left;font-weight:700}
td{padding:4px 6px;border-bottom:1px solid #E6EDF5}
tr:nth-child(even) td{background:#F8FBFD}
.figure{margin:2mm 0 4mm;text-align:center;page-break-inside:avoid}
.figure img{max-width:100%;border:1px solid #E1EAF2;border-radius:4px}
.cap{font-size:8.3pt;color:#6B7C93;margin-top:1mm}
.callout{background:#F3F9FB;border-left:4px solid #0E7C86;padding:3mm 4mm;margin:3mm 0;font-size:9.2pt}
.warn{background:#FFF8EC;border-left-color:#F2A541}
.formula{font-family:Consolas,"Courier New",monospace;background:#F6F9FC;border:1px solid #E6EDF5;border-radius:4px;padding:3mm 4mm;font-size:9pt;line-height:1.85;margin:2mm 0 3mm}
.two{display:flex;gap:6mm}.two>div{flex:1}
.small{font-size:8.5pt;color:#6B7C93}
.ref{font-size:8.7pt;line-height:1.65;margin-bottom:1.2mm}
footer{font-size:8pt;color:#94A6B7;text-align:center;margin-top:8mm}
</style></head><body>

<div class="cover">
  <div class="kicker">人工智能与计算科学 A · 期末考核（题目三 拓展题）</div>
  <h1>脑卒中病灶自动<br>分割与测量</h1>
  <div class="sub">——基于 ISLES-2022 多模态 MRI 的 MLP / CNN / U-Net 对比实验</div>
  <div class="meta">
    汇报人：丁俊毅 · 1120260492<br>
    日期：2027 年 1 月<br><br>
    <span class="badge">250 例多中心 MRI</span><span class="badge">3 模态</span><span class="badge">患者级 7.0 : 1.5 : 1.5</span><span class="badge">网站 + 小程序</span>
  </div>
</div>

<div class="break"></div>
<h2>摘要</h2>
<p>针对缺血性卒中病灶边界模糊、人工勾画耗时且一致性受限的问题，本实验在 ISLES-2022 多中心多模态 MRI 数据集上完成了从数据获取、预处理、患者级划分、三种模型训练到指标评价与可视化展示的完整流程。数据集包含 __NCASES__ 例患者的 FLAIR、DWI、ADC 三个序列及专家标注。所有影像统一重采样至专家标注网格，逐例归一化后取 __NSLICES__ 张 128×128 轴位切片，按 7.0:1.5:1.5 划分为 175/37/38 例。实验在相同训练预算下比较 MLP、CNN 与 U-Net：测试集上 __BEST__ 的 Dice 为 __BESTDICE__，IoU 为 __BESTIOU__，Pixel Accuracy 为 __BESTPA__。结果表明，跳跃连接与编码器-解码器结构优于无空间先验的 MLP 与无解码器的 CNN；同时，固定 0.5 阈值并非最优，验证集阈值选择对 Precision/Recall 平衡十分重要。</p>
<p class="small">关键词：缺血性卒中；病灶分割；多模态 MRI；U-Net；ISLES-2022</p>

<h2>1 背景与任务</h2>
<p>缺血性卒中是常见的急性脑血管疾病，病灶的位置、体积与边界直接影响诊断、治疗决策与预后评估。FLAIR 对组织水肿敏感，DWI 在超急性期即可显示细胞毒性水肿，ADC 可辅助判断梗死核心；三种序列互补，但单靠人工逐层勾画耗时且存在观察者间差异。</p>
<p>本实验的任务是：输入同一患者的 FLAIR、DWI、ADC 三个三维 MRI 序列，输出与专家标注一致的病灶二值 mask，并在病例级计算 Dice、IoU、Pixel Accuracy、Precision 与 Recall。该任务属于像素级二分类，病灶像素占比远低于背景，存在明显的类别不平衡。</p>

<h2>2 数据集与预处理</h2>
<h3>2.1 ISLES-2022 数据集</h3>
<p>ISLES-2022 是 ISLES 2022 缺血性卒中病灶分割挑战赛的训练集（CC BY 4.0），共 250 例多中心 MRI，来自 3 个卒中中心，扫描设备包括 3T Philips / Siemens 与 1.5T Siemens。每例包含 FLAIR、DWI（b=1000）、ADC 与一个专家手动勾画的病灶 mask。数据已做去颅骨处理，但保留 native space，未做跨病例配准。</p>
<ul>
<li>病例数：250；模态：FLAIR / DWI / ADC；标注：专家 mask（0/1）。</li>
<li>切片与病灶：共 __NSLICES__ 张轴位切片，其中 __NPOS__ 张含病灶（__POSPCT__）；3 例为空病灶病例。</li>
<li>病灶体积：均值 __VMEAN__ mL，中位数 __VMED__ mL，范围 0–__VMAX__ mL，呈明显长尾分布。</li>
</ul>
<div class="figure"><img src="__FIGDS__"><div class="cap">图 1  ISLES-2022 病灶体积分布与患者级数据划分</div></div>

<h3>2.2 关键数据检查与预处理决策</h3>
<p>数据检查发现两个对实验设计影响很大的事实。第一，FLAIR 与 DWI/ADC 的原生分辨率不同：例如病例 0001 的 FLAIR 为 281×352×352、体素约 0.71 mm，而 DWI/ADC 与 mask 为 112×112×73、体素 2 mm。若把 DWI/ADC 上采样到 FLAIR 网格，会制造虚假细节并显著增加计算量；因此本实验以专家 mask 所在网格作为统一参考网格，将 FLAIR 重采样到 mask 网格。第二，病灶体积跨度极大（0–482 mL），且 3 例无病灶，因此划分时按病灶体积四分位分层，并保留空病灶病例用于检验假阳性。</p>
<div class="figure"><img src="__FIGPIPE__"><div class="cap">图 2  数据预处理六步流程</div></div>
<p>具体步骤为：（1）读取 NIfTI 并对三个模态与 mask 做 canonical 方向统一；（2）将 FLAIR、DWI、ADC 重采样到 mask 网格，图像用线性插值、mask 用最近邻；（3）对每个模态逐例做 1%–99% 分位截断并缩放到 [0,1]，背景保持 0，不使用任何跨病例统计量；（4）取轴位切片并缩放到 128×128；（5）按患者级划分训练/验证/测试集；（6）仅对训练集做水平翻转、±10° 旋转、0.9–1.1 缩放与 ±10% 强度缩放。</p>

<h3>2.3 患者级划分</h3>
<p>使用固定随机种子 42，按病灶体积四分位分层，将 250 例划分为训练集 175 例（70.0%）、验证集 37 例（14.8%）与测试集 38 例（15.2%）。同一患者的所有切片只属于一个子集，避免相邻切片泄漏。测试集包含 37 例有病灶病例与 1 例空病灶病例，仅用于最终评价。</p>
<table><tr><th>子集</th><th>病例数</th><th>阳性切片 / 总切片</th><th>平均体积 (mL)</th><th>中位体积 (mL)</th></tr>__SPLITROWS__</table>
<div class="figure"><img src="__FIGSPLIT__" style="width:78%"><div class="cap">图 3  三个子集的病灶体积分布（symlog 刻度）</div></div>

<h2>3 方法</h2>
<h3>3.1 MLP 基线</h3>
<p>MLP 将 3×128×128 的输入展平为 49,152 维向量，经过 512、256 两个隐藏层后输出 16,384 个像素 logit，再 reshape 为 128×128。隐藏层使用 BatchNorm、ReLU 与 Dropout(0.3)，参数量 29.51 M。该基线没有任何局部连接或权重共享，展平也破坏了二维邻域结构；保留它的目的不是追求精度，而是量化“空间归纳偏置”的价值。</p>
<h3>3.2 CNN 基线</h3>
<p>CNN 使用 4 个卷积块（32/64/128/256 通道），每个卷积块包含两层 3×3 卷积 + BatchNorm + ReLU，并以 2×2 最大池化逐级下采样到 16×16；随后用 1×1 卷积得到单通道粗分割，再双线性上采样回 128×128。参数量 1.17 M。该网络具有局部性和权重共享，但没有解码器与跳跃连接，末端空间分辨率仅 16×16，用于对照 U-Net 的必要性。</p>
<h3>3.3 U-Net</h3>
<p>U-Net 采用 4 级编码器-解码器：编码器每级两次 3×3 卷积后池化，通道数 32→64→128→256→512；解码器每级上采样后与同层编码特征拼接，再经过两次卷积。跳跃连接把高分辨率纹理直接送到对应解码层，使模型同时具备多尺度语义与精细边界。参数量 7.85 M。选择 U-Net 的理由是：医学图像分割中样本量通常有限，结构先验（局部性、多尺度、跳跃连接）往往比单纯增加参数量更有效。</p>
<div class="figure"><img src="__FIGUNET__" style="width:72%"><div class="cap">图 4  U-Net 结构示意（4 次下采样 / 4 次上采样 + 跳跃连接）</div></div>
<h3>3.4 损失函数与训练配置</h3>
<p>三个模型均使用组合损失：0.5 × BCEWithLogitsLoss（pos_weight=5）+ 0.5 × Soft Dice Loss。BCE 提供稳定的像素级梯度，Dice 直接优化区域重叠并缓解类别不平衡。优化器为 AdamW（lr=1e-3，weight decay=1e-4），余弦退火 15 个 epoch，批大小 32；训练使用 FP16 混合精度与梯度裁剪（max_norm=5.0）。数据采样使用 WeightedRandomSampler：含病灶切片权重 ×5，含脑但无病灶切片 ×1，空切片 ×0.2。</p>

<h2>4 评价指标与协议</h2>
<p>对每个测试病例，先累计整个三维体积的 TP、FP、FN、TN，再计算该病例的指标，最后对 38 例取均值与标准差。这样避免病灶大的切片数量多导致病例权重失衡。定义如下：</p>
<div class="formula">Dice = 2TP / (2TP + FP + FN)<br>IoU = TP / (TP + FP + FN)<br>Pixel Accuracy = (TP + TN) / (TP + TN + FP + FN)<br>Precision = TP / (TP + FP)<br>Recall = TP / (TP + FN)</div>
<p>检查点与阈值的选择严格限定在验证集：每个 epoch 结束后在验证集评估并保存检查点；训练结束后对 best 与 last 两个检查点分别做 0.10–0.90、步长 0.05 的阈值网格搜索，选择验证集 Dice 更高的检查点与阈值。测试集只评估一次，不参与任何调参。另报告 95% bootstrap 置信区间（10,000 次重采样）、配对 bootstrap 均值差与 Wilcoxon 符号秩检验。</p>
<div class="callout">需要特别说明，Pixel Accuracy 在本任务中区分度很低：病灶像素只占很小比例，即使 Dice 只有 0.3–0.6，Pixel Accuracy 仍可高于 0.995。因此本文以 Dice 与 IoU 为主要指标，Precision/Recall 用于解释多报与漏报的权衡。</div>

<h2>5 结果与分析</h2>
<h3>5.1 定量结果</h3>
<p>表 1 给出三个模型在测试集 38 例上的病例级均值 ± 标准差。__BEST__ 的 Dice 最高（__BESTDICE__，95% CI __BESTCI__），IoU 为 __BESTIOU__，Precision 为 __BESTPREC__，Recall 为 __BESTREC__。微平均 Dice 为 __BESTMICRO__。</p>
<table><tr><th>方法</th><th>检查点/阈值</th><th>Dice</th><th>IoU</th><th>Pixel Acc</th><th>Precision</th><th>Recall</th><th>参数量</th></tr>__METRICROWS__</table>
<div class="figure"><img src="__FIGBAR__" style="width:78%"><div class="cap">图 5  测试集指标对比（误差棒为病例级标准差）</div></div>

<h3>5.2 阈值与检查点选择</h3>
<p>图 6 展示了验证集 Dice 随阈值的变化。三个模型的最优阈值均偏离 0.5，尤其是训练后期模型倾向于保守或激进预测时，0.5 并非 Precision/Recall 的最佳平衡点。表 2 比较了验证集选择阈值与固定 0.5 阈值在测试集上的 Dice；本文的主结果使用验证集选择的阈值，并在测试集上不再调整。</p>
<table><tr><th>方法</th><th>选择阈值</th><th>验证集最优 Dice</th><th>测试 Dice（验证阈值）</th><th>测试 Dice（0.5）</th></tr>
__THRESHROWS__</table>
<div class="figure"><img src="__FIGTHR__" style="width:72%"><div class="cap">图 6  验证集阈值搜索曲线（圆点为选定阈值）</div></div>

<h3>5.3 定性结果</h3>
<p>图 7 展示测试集小、中、大三种病灶体积的代表性病例。绿色轮廓为专家标注，彩色填充为模型预测。U-Net 的预测更贴合病灶边界，尤其在中等与大病灶上形态更完整；CNN 常出现块状、边界粗糙的预测；MLP 的预测呈弥散或碎片状，难以形成稳定边界。</p>
<div class="figure"><img src="__FIGQUAL__"><div class="cap">图 7  测试集定性对比（FLAIR / 专家标注 / MLP / CNN / U-Net）</div></div>

<h3>5.4 误差分析</h3>
<p>按病灶体积四分位分层后（图 8），小病灶的 Dice 通常更低、方差更大；大病灶的 Dice 更高，但边界处仍可能欠分割或过分割。误差主要表现为两类：一类是 Recall 偏低（漏检小病灶或弱信号病灶），另一类是 Precision 偏低（预测向周围白质扩散）。2D 切片方法缺少层间上下文，可能导致相邻层面预测不一致，这是后续引入 3D 模型的主要动机。</p>
<div class="figure"><img src="__FIGERR__"><div class="cap">图 8  按病灶体积分层的 Dice 与病例级 Dice 分布</div></div>

<h3>5.5 统计比较与效率</h3>
<p>表 3 给出配对比较。需要强调，n=38 的配对检验应谨慎解读：p 值只说明在该测试集上的差异是否稳定，不等同于临床有效性；置信区间与效应量比单独的 p 值更重要。</p>
<table><tr><th>比较</th><th>均值差</th><th>95% CI</th><th>胜/平/负</th><th>Wilcoxon p</th></tr>__COMPROWS__</table>
<p>效率方面，MLP 参数量最大（29.51 M），训练约 __TMLP__ 分钟；CNN 最轻（1.17 M），约 __TCNN__ 分钟；U-Net 为 7.85 M，约 __TUNET__ 分钟。U-Net 在中等参数量与训练成本下取得最佳 Dice，是本实验更合理的选择。</p>
<div class="figure"><img src="__FIGEFF__" style="width:78%"><div class="cap">图 9  参数量、训练时间与测试 Dice 的权衡</div></div>

<h2>6 系统实现：网站与小程序</h2>
<p>为了满足“通过网站或小程序展示实验成果”的要求，本实验实现了两个前端：一个基于 Flask 的响应式网站，以及一个可导入微信开发者工具的微信小程序源码。网站包含总览、数据集、模型方法、训练过程、性能评估、分割画廊、在线体验与下载中心八个页面；所有图片、指标 JSON、训练日志与模型输出均在本地加载，不依赖外网 CDN。</p>
<div class="two">
<div><div class="figure"><img src="__APPWEB__"><div class="cap">图 10  网站总览页（实际运行截图）</div></div></div>
<div><div class="figure"><img src="__APPMOB__" style="width:62%"><div class="cap">图 11  移动端在线体验页</div></div></div>
</div>
<p>在线体验页加载测试集病例的真实预测概率图，后端根据模型阈值即时渲染叠加图并返回该病例的 Dice、IoU、Precision、Recall。小程序使用同一套 API：/api/overview 提供总览与指标，/api/cases 返回测试病例列表，/api/predict 返回逐病例指标，/overlay/&lt;model&gt;/&lt;cid&gt;.png 返回叠加图。小程序源码位于 app/miniprogram，使用微信开发者工具导入后，将 utils/api.js 中的 baseUrl 改为本机 Flask 地址并关闭域名校验即可运行。</p>
<div class="callout warn">声明：本系统仅用于课程学习与研究展示，不是医疗器械，不能用于临床诊断。</div>

<h2>7 局限与改进</h2>
<ul>
<li><b>2D 切片建模：</b>未使用层间上下文，可能出现层间不一致；后续可改为 3D U-Net 或 nnU-Net。</li>
<li><b>单次患者级划分：</b>仅使用 175 例训练、37 例验证、38 例测试；后续应做 5 折交叉验证并报告均值±标准差。</li>
<li><b>分辨率限制：</b>统一到 128×128 网格，细小病灶与边界可能被平滑；可尝试 192×192 或原分辨率 patch 训练。</li>
<li><b>外部验证缺失：</b>未在另一个中心或公开外部队列验证，存在中心/设备漂移风险。</li>
<li><b>评价维度有限：</b>目前以体素级指标为主，未做病灶级检测率、体积误差、边界距离（HD95/ASSD）与校准分析。</li>
<li><b>基线强度：</b>MLP/CNN 未做超参搜索，目的是控制变量而非追求各自最优；更公平的对比可在各自最佳超参下进行。</li>
</ul>

<h2>8 结论</h2>
<p>本实验在 ISLES-2022 上完成了脑卒中病灶分割的完整流水线，并在同一患者级划分、同一训练预算下比较 MLP、CNN 与 U-Net。__BEST__ 在测试集上取得最佳 Dice（__BESTDICE__），验证了编码器-解码器与跳跃连接在医学图像分割中的有效性；阈值与检查点严格在验证集选择，避免了测试集泄漏。网站与小程序把数据、模型、训练过程、指标与分割样例整合为可交互的展示，便于答辩演示与复核。</p>

<h2>参考文献</h2>
<div class="ref">[1] Petzsche M R H, de la Rosa E, Hanning U, et al. ISLES 2022: A multi-center magnetic resonance imaging stroke lesion segmentation dataset. arXiv:2206.06694, 2022.</div>
<div class="ref">[2] Ronneberger O, Fischer P, Brox T. U-Net: Convolutional Networks for Biomedical Image Segmentation. MICCAI, 2015.</div>
<div class="ref">[3] Isensee F, Jaeger P F, Kohl S A A, et al. nnU-Net: a self-configuring method for deep learning-based biomedical image segmentation. Nature Methods, 2021.</div>
<div class="ref">[4] Goodfellow I, Bengio Y, Courville A. Deep Learning. MIT Press, 2016.</div>
<footer>人工智能与计算科学 A · 期末考核（题目三 拓展题） · 2027 年 1 月</footer>
</body></html>"""

    def rel(p):
        return Path(p).resolve().as_uri()

    reps = {
        "__NCASES__": str(st["n_cases"]),
        "__NSLICES__": f"{st['total_slices']:,}",
        "__NPOS__": f"{st['positive_slices']:,}",
        "__POSPCT__": f"{100*st['positive_slices']/st['total_slices']:.1f}%",
        "__VMEAN__": f"{st['lesion_volume_ml']['mean']:.1f}",
        "__VMED__": f"{st['lesion_volume_ml']['median']:.1f}",
        "__VMAX__": f"{st['lesion_volume_ml']['max']:.0f}",
        "__BEST__": label[best],
        "__BESTDICE__": f"{bm['test']['dice']['mean']:.3f} ± {bm['test']['dice']['std']:.3f}",
        "__BESTIOU__": f"{bm['test']['iou']['mean']:.3f}",
        "__BESTPA__": f"{bm['test']['pixel_acc']['mean']:.4f}",
        "__BESTCI__": f"{bm['test_dice_ci95'][0]:.3f}–{bm['test_dice_ci95'][1]:.3f}",
        "__BESTPREC__": f"{bm['test']['precision']['mean']:.3f}",
        "__BESTREC__": f"{bm['test']['recall']['mean']:.3f}",
        "__BESTMICRO__": f"{bm['test_micro']['dice']:.3f}",
        "__SPLITROWS__": split_rows,
        "__METRICROWS__": metric_rows,
        "__COMPROWS__": comp_rows,
        "__THRESHROWS__": "".join(
            f"<tr><td>{label[m]}</td><td>{metrics[m]['threshold']:.2f}</td><td>{metrics[m]['val_best']['dice']:.3f}</td>"
            f"<td>{metrics[m]['test']['dice']['mean']:.3f}</td><td>{metrics[m]['test_at_0.5']['dice']['mean']:.3f}</td></tr>" for m in MODELS
        ),
        "__TMLP__": f"{tmin['mlp']:.1f}", "__TCNN__": f"{tmin['cnn']:.1f}", "__TUNET__": f"{tmin['unet']:.1f}",
        "__FIGDS__": rel(FIG/"fig_dataset_stats.png"),
        "__FIGPIPE__": rel(FIG/"fig_pipeline.png"),
        "__FIGSPLIT__": rel(FIG/"fig_split_volume.png"),
        "__FIGUNET__": rel(FIG/"fig_arch_unet.png"),
        "__FIGBAR__": rel(FIG/"fig_metrics_bar.png"),
        "__FIGTHR__": rel(FIG/"fig_thresholds.png"),
        "__FIGQUAL__": rel(FIG/"fig_qualitative.png"),
        "__FIGERR__": rel(FIG/"fig_error_analysis.png"),
        "__FIGEFF__": rel(FIG/"fig_efficiency.png"),
        "__APPWEB__": rel(FIG/"app_desktop.png"),
        "__APPMOB__": rel(FIG/"app_mobile.png"),
    }
    for k, v in reps.items():
        html = html.replace(k, v)
    out = DOCS / "实验报告.html"
    out.write_text(html, encoding="utf-8")
    print("wrote", out)

if __name__ == "__main__":
    main()
