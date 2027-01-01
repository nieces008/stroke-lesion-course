import json, numpy as np
from pathlib import Path
from PIL import Image
root=Path('.')
cid='sub-strokecase0193'
d=np.load(Path(r'D:\datasets\ISLES-2022\processed_128')/f'{cid}.npz')
imgs=d['images']; mask=d['mask']
areas=mask.reshape(mask.shape[0],-1).sum(1)
k=int(np.argmax(areas))
out=root/'site/assets/demo'; out.mkdir(parents=True, exist_ok=True)
for c,name in enumerate(['flair','dwi','adc']):
    Image.fromarray(imgs[k,c]).save(out/f'{name}.png')
meta=json.loads((root/'results/metrics_cnn.json').read_text(encoding='utf-8'))
row=next(r for r in meta['per_case'] if r['case_id']==cid)
print('slice', k, 'area', int(areas[k]), 'dice', row['dice'], 'roi')
