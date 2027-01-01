from pathlib import Path
root=Path(r"D:\datasets\ISLES-2022")
for f in root.rglob("*"):
    if f.is_file() and f.suffix.lower() in [".tsv",".json",".md",""] and ("sub-strokecase" not in str(f)):
        print(f)
