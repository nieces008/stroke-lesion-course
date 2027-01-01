from pathlib import Path
from collections import Counter
root=Path(r"D:\datasets\ISLES-2022")
files=list(root.rglob("*"))
print("total files", len(files))
c=Counter(f.name.split("_")[-1] if f.is_file() else "DIR" for f in files)
print(c.most_common(30))
# per subset
for sub in ["ISLES-2022-1","ISLES-2022-2"]:
    p=root/sub
    fs=list(p.rglob("*"))
    print(sub, "masks", sum(1 for f in fs if f.name.endswith("_msk.nii.gz")), "dwi", sum(1 for f in fs if f.name.endswith("_dwi.nii.gz")), "flair", sum(1 for f in fs if f.name.endswith("_FLAIR.nii.gz")), "adc", sum(1 for f in fs if f.name.endswith("_adc.nii.gz")))
print(next(f for f in files if f.name.endswith("_msk.nii.gz")))
