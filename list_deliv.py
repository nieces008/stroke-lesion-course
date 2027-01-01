from pathlib import Path
D=Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\deliverables")
for p in sorted(D.iterdir()):
    if p.is_file(): print(f"{p.stat().st_size/1e6:8.2f} MB  {p.name}")
