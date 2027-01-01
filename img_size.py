from PIL import Image
from pathlib import Path
for n in ["app_mobile.png","app_desktop.png"]:
    p=Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\results\figures")/n
    im=Image.open(p); print(n, im.size)
