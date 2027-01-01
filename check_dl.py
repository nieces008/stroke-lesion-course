from pathlib import Path
import os,time
tmp=Path(os.environ["TEMP"])
items=[]
for d in tmp.glob("pip-*"):
    for f in d.rglob("*"):
        if f.is_file() and f.stat().st_size>1000000:
            items.append((f.stat().st_size, f))
items.sort(reverse=True)
for s,f in items[:8]:
    print(round(s/1024/1024,1), f.name, time.strftime("%H:%M:%S", time.localtime(f.stat().st_mtime)))
