import json
from pathlib import Path
r=Path(r"C:\Users\ASUS\.openclaw\workspace\stroke-lesion-course\results")
for m in ["mlp","cnn","unet"]:
    d=json.loads((r/f"metrics_{m}.json").read_text(encoding="utf-8"))
    print(m, "ckpt",d["checkpoint"],"epoch",d["best_epoch"],"thr",d["threshold"],"valbest",round(d["val_best"]["dice"],4))
    for k in ["dice","iou","pixel_acc","precision","recall"]:
        v=d["test"][k]; print(" ",k, round(v["mean"],4), round(v["std"],4))
    print("  at0.5 dice", round(d["test_at_0.5"]["dice"]["mean"],4), "ci", [round(x,4) for x in d["test_dice_ci95"]], "micro", round(d["test_micro"]["dice"],4))
