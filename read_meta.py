from pathlib import Path
p=Path(r"D:\datasets\ISLES-2022\ISLES-2022-2")
for n in ["README","dataset_description.json","participants.tsv"]:
    f=p/n
    print("====",n)
    txt=f.read_text(errors="ignore")
    print(txt[:4000])
