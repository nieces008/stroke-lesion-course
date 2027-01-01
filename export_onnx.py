import torch, torch.nn as nn
from pathlib import Path
from src.models import build_model
root=Path('.')
ck=torch.load(root/'runs/cnn/best.pt', map_location='cpu', weights_only=False)
m=build_model('cnn')
m.load_state_dict(ck['state_dict'])
m.eval()
class W(nn.Module):
    def __init__(self,m):
        super().__init__(); self.m=m
    def forward(self,x): return torch.sigmoid(self.m(x))
w=W(m).eval()
x=torch.randn(1,3,128,128)
out=root/'site/assets/model'
out.mkdir(parents=True, exist_ok=True)
try:
    torch.onnx.export(w, x, str(out/'cnn.onnx'), input_names=['input'], output_names=['prob'], opset_version=17, dynamo=False, do_constant_folding=True)
    print('exported', (out/'cnn.onnx').stat().st_size)
except Exception as e:
    print('ERR', type(e).__name__, str(e)[:800])
