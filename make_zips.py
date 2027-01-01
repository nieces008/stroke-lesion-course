from pathlib import Path
import zipfile

P = Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course")
D = P / "deliverables"

def add_tree(zf, root, include=None, exclude=None):
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(P)
        if exclude and any(rel.match(x) for x in exclude):
            continue
        zf.write(p, rel.as_posix())

# 1) mini-program source
with zipfile.ZipFile(D/"微信小程序源码.zip", "w", zipfile.ZIP_DEFLATED) as zf:
    add_tree(zf, P/"app"/"miniprogram")

# 2) full code + key results
with zipfile.ZipFile(D/"完整代码与结果.zip", "w", zipfile.ZIP_DEFLATED) as zf:
    for name in ["README.md", "requirements.txt"]:
        zf.write(P/name, name)
    for folder in ["src", "app", "slides", "data", "results", "docs"]:
        add_tree(zf, P/folder, exclude=["**/__pycache__/*", "**/*.pyc"])
    # histories + selected checkpoints
    for m in ["mlp", "cnn", "unet"]:
        zf.write(P/"runs"/m/"history.json", f"runs/{m}/history.json")
        if m in ["cnn", "unet"]:
            zf.write(P/"runs"/m/"best.pt", f"runs/{m}/best.pt")
    # reports and slides source
    for name in ["脑卒中病灶分割_期末汇报.pptx", "实验报告.pdf", "汇报讲稿.md"]:
        if (D/name).exists():
            zf.write(D/name, name)

print("zips written")
for n in ["微信小程序源码.zip", "完整代码与结果.zip"]:
    print(n, round((D/n).stat().st_size/1e6, 2), "MB")
