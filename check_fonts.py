import matplotlib.font_manager as fm
names=sorted({f.name for f in fm.fontManager.ttflist})
print([n for n in names if any(k in n for k in ["YaHei","SimHei","SimSun","Noto","Arial","Segoe"])][:30])
