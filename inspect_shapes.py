import nibabel as nib
from pathlib import Path
from collections import Counter
root=Path(r"D:\datasets\ISLES-2022")
cnt=Counter(); cnt_f=Counter(); shapes=[]
for cid in [f"sub-strokecase{i:04d}" for i in range(1,251)]:
    m=root/"ISLES-2022-1"/"derivatives"/cid/"ses-0001"/f"{cid}_ses-0001_msk.nii.gz"
    im=nib.load(str(m)); cnt[im.shape]+=1
    sub="ISLES-2022-1" if (root/"ISLES-2022-1"/cid).exists() else "ISLES-2022-2"
    f=root/sub/cid/"ses-0001"/"anat"/f"{cid}_ses-0001_FLAIR.nii.gz"
    imf=nib.load(str(f)); cnt_f[imf.shape]+=1
    if len(shapes)<5: shapes.append((cid,im.shape,imf.shape))
print("mask shapes", cnt.most_common(10))
print("flair shapes", cnt_f.most_common(10))
print(shapes)
