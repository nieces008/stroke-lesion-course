import json, shutil
from pathlib import Path
import pandas as pd
P=Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course")
D=P/"deliverables"; D.mkdir(exist_ok=True)
shutil.copy2(P/"results"/"per_case_metrics.csv", D/"测试集逐病例指标.csv")
rows=[]
for m in ["mlp","cnn","unet"]:
    d=json.loads((P/"results"/f"metrics_{m}.json").read_text(encoding="utf-8"))
    rows.append({"model":m,"checkpoint":d["checkpoint"],"threshold":d["threshold"],"params":d["params"],
                 **{f"{k}_mean":d["test"][k]["mean"] for k in ["dice","iou","pixel_acc","precision","recall"]},
                 **{f"{k}_std":d["test"][k]["std"] for k in ["dice","iou","pixel_acc","precision","recall"]}})
pd.DataFrame(rows).to_csv(D/"模型对比指标.csv", index=False, encoding="utf-8-sig")
print("ok")
