import json, subprocess
from pathlib import Path
root=Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\app\miniprogram")
for p in root.rglob("*.json"):
    try: json.loads(p.read_text(encoding="utf-8"))
    except Exception as e: print("BAD JSON", p, e)
for p in root.rglob("*.js"):
    r=subprocess.run(["node","--check",str(p)],capture_output=True,text=True)
    if r.returncode: print("BAD JS", p, r.stderr[:300])
print("checked", len(list(root.rglob('*.json'))), len(list(root.rglob('*.js'))))
