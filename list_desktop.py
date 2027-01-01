from pathlib import Path
import time
for d in [Path(r"C:\Users\ASUS\Desktop"), Path(r"C:\Users\ASUS\Desktop\期末")]:
    print("===", d)
    if not d.exists(): continue
    items=[]
    for f in d.iterdir():
        try: items.append((f.stat().st_mtime, f.name, f.stat().st_size, f.is_dir()))
        except: pass
    for m,n,s,isd in sorted(items, reverse=True)[:25]:
        print(time.strftime("%m-%d %H:%M", time.localtime(m)), "DIR" if isd else s, n)
