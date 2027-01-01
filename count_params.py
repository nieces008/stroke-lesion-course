import sys
sys.path.insert(0, r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\src")
from models import build_model, count_parameters
for n in ["mlp","cnn","unet"]:
    m=build_model(n)
    print(n, count_parameters(m), sum(p.numel() for p in m.parameters()))
