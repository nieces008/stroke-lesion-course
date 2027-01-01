# 脑卒中病灶自动分割与测量（ISLES-2022）

题目三（拓展题）完整项目：数据获取与预处理、MLP / CNN / U-Net 三种方法训练与评价、Flask 网站、微信小程序源码、PPT 与实验报告。

## 结果摘要（测试集 38 例，病例级均值 ± 标准差）

| 方法 | Dice | IoU | Precision | Recall | 参数量 |
|---|---|---|---|---|---|
| MLP | 0.221 ± 0.231 | 0.145 ± 0.164 | 0.194 ± 0.224 | 0.333 ± 0.287 | 29.51 M |
| CNN | 0.574 ± 0.246 | 0.439 ± 0.223 | 0.543 ± 0.270 | 0.662 ± 0.220 | 1.17 M |
| **U-Net** | **0.620 ± 0.270** | **0.498 ± 0.256** | **0.590 ± 0.299** | **0.744 ± 0.230** | 7.85 M |

- 数据：250 例 ISLES-2022，15,684 张 128×128 轴位切片，患者级 7.0:1.5:1.5 划分（175/37/38）。
- 阈值与检查点只在验证集选择；测试集只评估一次。
- 报告：Dice / IoU / Pixel Accuracy / Precision / Recall、95% bootstrap CI、配对 Wilcoxon 检验、病灶体积分层分析。

## 目录

- `src/`：预处理、划分、模型、训练、评价、统计分析与作图脚本。
- `runs/`：三个模型的检查点与逐 epoch 训练日志（`history.json`）。检查点文件体积较大，不随 Git 仓库提交，可按下方命令重新训练生成。
- `results/`：指标 JSON、逐病例 CSV、图、分割画廊与测试集概率图。
- `app/`：Flask 网站（`app.py`、`templates/`、`static/`）与微信小程序源码（`miniprogram/`）。
- `slides/`：PPT 生成脚本与版式辅助模块。
- `docs/`：实验报告 HTML / Markdown。
- `deliverables/`：可直接提交的 PPT、PDF 报告、讲稿、压缩包。
- `site/`：可部署到 GitHub Pages 的静态展示网站（无需后端）。在线体验区支持上传 FLAIR/DWI/ADC 三张切片，使用 CNN ONNX 在浏览器本地推理；模型位于 `site/assets/model`，ORT 加载器在 `site/assets/vendor/ort`，WASM 运行时由 jsDelivr CDN 提供。

## 运行

环境：Python 3.14（PyTorch 2.9.1 + CUDA 12.8）、NVIDIA RTX 5070 Laptop 8 GB。

```powershell
# 如果本机还没有 PyTorch，先单独安装 CUDA 12.8 版本：
# py -3.14 -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cu128
py -3.14 -m pip install -r requirements.txt
py -3.14 src\preprocess.py
py -3.14 src\make_split.py
py -3.14 src\train.py --model unet --epochs 15 --batch 32
py -3.14 src\train.py --model cnn  --epochs 15 --batch 32
py -3.14 src\train.py --model mlp  --epochs 15 --batch 32
py -3.14 src\evaluate.py --models mlp cnn unet
py -3.14 src\analyze.py
py -3.14 src\plot_results.py
py -3.14 slides\build_ppt.py
py -3.14 src\build_report.py
```

数据默认路径：`D:\datasets\ISLES-2022`；预处理产物在 `D:\datasets\ISLES-2022\processed_128`。如果换机器，修改 `src/data.py`、`src/preprocess.py` 与 `app/app.py` 中的路径。

## 网站与小程序

静态展示网站位于 `site/`，可直接由 GitHub Pages 托管；“在线体验”区可上传三张配准切片做浏览器本地 CNN 推理，也可加载示例病例 #0193。本地预览：

```powershell
py -3.14 -m http.server 8765 --directory site
# 打开 http://127.0.0.1:8765
```

动态 Flask 网站：

```powershell
py -3.14 app\app.py
# 打开 http://127.0.0.1:5000
```

微信小程序：用微信开发者工具导入 `app/miniprogram`，AppID 可选择测试号；修改 `utils/api.js` 的 `baseUrl` 为 Flask 地址（真机预览时改为电脑局域网 IP），并在“详情 → 本地设置”勾选“不校验合法域名”。

## 声明

仅用于课程学习与研究展示，不是医疗器械，不能用于临床诊断。数据许可：ISLES-2022，CC BY 4.0。
