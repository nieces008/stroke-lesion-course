import nibabel as nib, numpy as np
from pathlib import Path
root=Path(r"D:\datasets\ISLES-2022")
cid="sub-strokecase0001"
img1=root/"ISLES-2022-1"/cid/"ses-0001"
msk=root/"ISLES-2022-1"/"derivatives"/cid/"ses-0001"/f"{cid}_ses-0001_msk.nii.gz"
for name,p in [("FLAIR",img1/"anat"/f"{cid}_ses-0001_FLAIR.nii.gz"),("DWI",img1/"dwi"/f"{cid}_ses-0001_dwi.nii.gz"),("ADC",img1/"dwi"/f"{cid}_ses-0001_adc.nii.gz"),("MSK",msk)]:
    im=nib.as_closest_canonical(nib.load(str(p)))
    a=np.asarray(im.dataobj)
    print(name, im.shape, im.get_data_dtype(), "min/max", float(a.min()), float(a.max()), "nonzero", int((a>0).sum()), "aff", np.round(im.affine,2).tolist())
print("orig not canonical")
im=nib.load(str(msk)); print(im.shape, np.round(im.affine,2).tolist())
