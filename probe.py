import importlib.util as u, sys
mods = ["torch","nibabel","numpy","scipy","PIL","matplotlib","sklearn","flask","pptx","docx","pandas","tqdm","cv2","seaborn"]
print(sys.version)
for m in mods:
    print(m, bool(u.find_spec(m)))
