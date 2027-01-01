# NeuroSeg 微信小程序（课程演示）

与 Flask 网站共用同一套 API。

## 运行步骤

1. 启动后端：
   ```powershell
   py -3.14 app\app.py
   ```
2. 打开微信开发者工具，导入 `app/miniprogram` 目录。
3. AppID 选择“测试号”或 `touristappid`。
4. 在“详情 → 本地设置”勾选“不校验合法域名、web-view（业务域名）、TLS 版本以及 HTTPS 证书”。
5. 修改 `utils/api.js` 的 `baseUrl`：
   - 开发者工具模拟器：`http://127.0.0.1:5000`
   - 真机预览：`http://<电脑局域网IP>:5000`（Flask 默认只监听 127.0.0.1，真机预览需把 `app/app.py` 最后一行 host 改为 `0.0.0.0`）
6. 编译预览。

## 页面

- 总览：KPI、三模型 Dice、流程
- 数据集：模态样例、划分、预处理、体积分布
- 模型：MLP / CNN / U-Net 结构与参数
- 结果：指标、指标对比、分割画廊、误差
- 体验：测试病例选择、模型切换、叠加图与逐病例指标

## 接口

- `GET /api/overview`：数据集统计、划分、三模型指标
- `GET /api/cases`：测试集病例列表
- `GET /api/gallery`：画廊条目
- `GET /api/predict?case=<id>&model=<unet|cnn|mlp>`：逐病例指标 + base64 叠加图
- `GET /overlay/<model>/<cid>.png`：叠加图 PNG（小程序直接使用）

仅用于课程学习与研究展示，不是医疗器械。
