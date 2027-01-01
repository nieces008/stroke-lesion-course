from pathlib import Path
for folder in ["runs","results"]:
    print("---",folder)
    items=[]
    for p in (Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course")/folder).rglob("*"):
        if p.is_file(): items.append((p.stat().st_size,p))
    for s,p in sorted(items,reverse=True)[:10]:
        print(round(s/1e6,2), p.relative_to(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course"))
