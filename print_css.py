from pathlib import Path
p=Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\app\static\style.css")
txt=p.read_text(encoding="utf-8")
print(txt[-1800:])
