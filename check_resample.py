import time, numpy as np, nibabel as nib
from nibabel.processing import resample_from_to
from pathlib import Path
root=Path(r"D:\datasets\ISLES-2022")
cid="sub-strokecase0001"
f=root/"ISLES-2022-1"/cid/"ses-0001"/"anat"/f"{cid}_ses-0001_FLAIR.nii.gz"
m=root/"ISLES-2022-1"/"derivatives"/cid/"ses-0001"/f"{cid}_ses-0001_msk.nii.gz"
t=time.time(); ref=nib.as_closest_canonical(nib.load(str(m))); fi=nib.as_closest_canonical(nib.load(str(f)))
print("loaded",time.time()-t, ref.shape, fi.shape)
t=time.time(); fr=resample_from_to(fi,(ref.shape,ref.affine),order=1); print("resampled",time.time()-t)
a=np.asarray(fr.dataobj); mm=np.asarray(ref.dataobj)
print(a.shape, a.min(), a.max(), mm.sum(), (a[mm>0]>0).mean())
# save snapshots for visual check
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
k=int(np.argmax(mm.sum(axis=(0,1))))
fig,ax=plt.subplots(1,3,figsize=(9,3))
ax[0].imshow(a[:,:,k].T,cmap="gray",origin="lower"); ax[0].set_title("FLAIR->mask grid")
ax[1].imshow(mm[:,:,k].T,cmap="gray",origin="lower"); ax[1].set_title("mask")
ax[2].imshow(a[:,:,k].T,cmap="gray",origin="lower"); ax[2].contour(mm[:,:,k].T,levels=[0.5],colors="r")
ax[2].set_title("overlay")
for x in ax: x.axis("off")
plt.tight_layout(); plt.savefig("reports/check_resample.png",dpi=120); print("saved")
